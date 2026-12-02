using System.Data;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage;
using Microsoft.Extensions.Logging;
using Npgsql;

namespace GymNet.Modules.Payments;

public record ReconcileProviderPayment(
    string ProviderReference,
    string ProviderEventId,
    string ProviderStatus,
    decimal CapturedAmount,
    string Currency,
    DateTimeOffset OccurredAt) : ICommand<Result>;

public class ReconcileProviderPaymentHandler(
    PaymentsDbContext db,
    IMessageBus bus,
    TimeProvider clock,
    ILogger<ReconcileProviderPaymentHandler> log)
    : ICommandHandler<ReconcileProviderPayment, Result>
{
    private const int MaxAttempts = 4;
    private const decimal VatRate = 0.22m;
    private const decimal AmountTolerance = 0.01m;

    public async Task<Result> Handle(ReconcileProviderPayment cmd, CancellationToken ct)
    {
        if (string.IsNullOrWhiteSpace(cmd.ProviderReference) || string.IsNullOrWhiteSpace(cmd.ProviderEventId))
        {
            log.LogWarning("Provider callback without reference or event id");
            return Result.Failure(new Error("validation", "Riferimento del provider mancante"));
        }
        if (cmd.Currency != "EUR")
        {
            log.LogWarning("Provider callback {Event} in unexpected currency {Currency}", cmd.ProviderEventId, cmd.Currency);
            return Result.Failure(new Error("payment.currency", "Valuta non gestita"));
        }

        PaymentCompleted? completed = null;

        for (var attempt = 1; attempt <= MaxAttempts; attempt++)
        {
            await using IDbContextTransaction tx = await db.Database.BeginTransactionAsync(IsolationLevel.RepeatableRead, ct);
            try
            {
                var payment = await db.Payments.SingleOrDefaultAsync(p => p.ProviderReference == cmd.ProviderReference, ct);
                if (payment is null)
                {
                    log.LogWarning("Provider callback for unknown reference {Reference}", cmd.ProviderReference);
                    await tx.RollbackAsync(ct);
                    return Result.Failure(new Error("not_found", "Pagamento sconosciuto"));
                }

                if (payment.LastProviderEventId == cmd.ProviderEventId)
                {
                    log.LogInformation("Provider event {Event} already reconciled", cmd.ProviderEventId);
                    await tx.RollbackAsync(ct);
                    return Result.Success();
                }

                if (payment.Status != PaymentStatus.Started)
                {
                    log.LogWarning("Provider event {Event} for payment {Payment} in status {Status}",
                        cmd.ProviderEventId, payment.Id, payment.Status);
                    await tx.RollbackAsync(ct);
                    return Result.Failure(new Error("payment.closed", "Pagamento già chiuso"));
                }

                switch (cmd.ProviderStatus)
                {
                    case "failed":
                    case "canceled":
                        payment.MarkFailed(cmd.ProviderEventId);
                        await db.SaveChangesAsync(ct);
                        await tx.CommitAsync(ct);
                        log.LogInformation("Payment {Payment} failed at provider", payment.Id);
                        return Result.Success();

                    case "succeeded":
                        break;

                    default:
                        log.LogWarning("Unhandled provider status {Status}", cmd.ProviderStatus);
                        await tx.RollbackAsync(ct);
                        return Result.Failure(new Error("payment.status", "Stato del provider non gestito"));
                }

                var difference = cmd.CapturedAmount - payment.Amount;
                if (difference < -AmountTolerance)
                {
                    payment.MarkDisputed(cmd.ProviderEventId);
                    await db.SaveChangesAsync(ct);
                    await tx.CommitAsync(ct);
                    log.LogWarning("Payment {Payment} underpaid by {Amount}", payment.Id, -difference);
                    return Result.Failure(new Error("payment.underpaid", "Importo incassato inferiore al dovuto"));
                }

                payment.MarkCaptured(cmd.ProviderEventId, cmd.OccurredAt);

                if (difference > AmountTolerance)
                {
                    var credit = await db.MemberCredits.SingleOrDefaultAsync(c => c.MemberId == payment.MemberId, ct);
                    if (credit is null)
                    {
                        credit = new MemberCredit(payment.MemberId);
                        db.MemberCredits.Add(credit);
                    }
                    credit.Add(difference);
                    log.LogInformation("Payment {Payment} overpaid, {Amount} moved to member credit", payment.Id, difference);
                }

                if (!string.IsNullOrEmpty(payment.PromoCode))
                {
                    var campaign = await db.PromoCampaigns.SingleOrDefaultAsync(p => p.Code == payment.PromoCode, ct);
                    if (campaign is not null)
                    {
                        try
                        {
                            campaign.Redeem(DateOnly.FromDateTime(cmd.OccurredAt.UtcDateTime));
                        }
                        catch (InvalidOperationException ex)
                        {
                            log.LogWarning("Promo {Code} not redeemed for payment {Payment}: {Reason}",
                                payment.PromoCode, payment.Id, ex.Message);
                        }
                    }
                }

                var year = cmd.OccurredAt.Year;
                var number = await db.Database
                    .SqlQuery<long>($"SELECT nextval('payments.invoice_number_seq') AS \"Value\"")
                    .SingleAsync(ct);
                var net = Math.Round(cmd.CapturedAmount / (1 + VatRate), 2, MidpointRounding.AwayFromZero);
                var vat = cmd.CapturedAmount - net;
                db.Invoices.Add(new Invoice(Guid.NewGuid(), year, number, payment.Id, payment.MemberId, net, vat));

                await db.SaveChangesAsync(ct);
                await tx.CommitAsync(ct);

                completed = new PaymentCompleted(Guid.NewGuid(), payment.Id, payment.MembershipId, payment.Purpose,
                    payment.Entries, cmd.OccurredAt);
                log.LogInformation("Payment {Payment} reconciled, invoice {Year}/{Number}", payment.Id, year, number);
                break;
            }
            catch (DbUpdateConcurrencyException ex)
            {
                await tx.RollbackAsync(ct);
                db.ChangeTracker.Clear();
                log.LogWarning(ex, "Concurrency conflict reconciling {Reference}, attempt {Attempt}", cmd.ProviderReference, attempt);
                if (attempt == MaxAttempts) throw;
                await Task.Delay(TimeSpan.FromMilliseconds(100 * attempt), ct);
            }
            catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" } pg)
            {
                await tx.RollbackAsync(ct);
                db.ChangeTracker.Clear();
                if (pg.ConstraintName == "IX_Invoices_PaymentId")
                {
                    log.LogInformation("Invoice for {Reference} already issued by a concurrent callback", cmd.ProviderReference);
                    return Result.Success();
                }
                log.LogWarning("Duplicate key {Constraint} reconciling {Reference}, attempt {Attempt}",
                    pg.ConstraintName, cmd.ProviderReference, attempt);
                if (attempt == MaxAttempts) throw;
            }
            catch (PostgresException ex) when (ex.SqlState is "40001" or "40P01")
            {
                await tx.RollbackAsync(ct);
                db.ChangeTracker.Clear();
                log.LogWarning("Serialization failure {State} reconciling {Reference}, attempt {Attempt}",
                    ex.SqlState, cmd.ProviderReference, attempt);
                if (attempt == MaxAttempts) throw;
                await Task.Delay(TimeSpan.FromMilliseconds(50 * attempt), ct);
            }
        }

        if (completed is null)
            return Result.Failure(new Error("payment.reconcile_failed", "Riconciliazione non riuscita"));

        try
        {
            await bus.PublishAsync(completed, ct);
        }
        catch (Exception ex)
        {
            log.LogError(ex, "PaymentCompleted for {Payment} not published at {Now}", completed.PaymentId, clock.GetUtcNow());
            throw;
        }

        return Result.Success();
    }
}
