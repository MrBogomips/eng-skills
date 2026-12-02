using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Payments;

public record RefundPayment(Guid PaymentId, string Reason) : ICommand<Result>;

public class RefundPaymentHandler(PaymentsDbContext db, TimeProvider clock) : ICommandHandler<RefundPayment, Result>
{
    public async Task<Result> Handle(RefundPayment cmd, CancellationToken ct)
    {
        await using var tx = await db.Database.BeginTransactionAsync(ct);

        var payment = await db.Payments.SingleOrDefaultAsync(p => p.Id == cmd.PaymentId, ct);
        if (payment is null)
            return Result.Failure(new Error("not_found", "Pagamento inesistente"));
        if (payment.Status != PaymentStatus.Captured)
            return Result.Failure(new Error("payment.not_refundable", "Pagamento non rimborsabile"));

        payment.Refund();
        db.CreditNotes.Add(new CreditNote(Guid.NewGuid(), payment.Id, payment.Amount, cmd.Reason, clock.GetUtcNow()));

        await db.SaveChangesAsync(ct);
        await tx.CommitAsync(ct);
        return Result.Success();
    }
}
