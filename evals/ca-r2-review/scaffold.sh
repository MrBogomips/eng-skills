#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# GymNet

Monolite modulare .NET 10 per una rete di palestre: abbonamenti, prenotazione dei corsi, pagamenti e
notifiche ai soci. PostgreSQL con EF Core, un `DbContext` e uno schema per modulo.

## Moduli

- `Memberships`: soci e abbonamenti (piano, periodo di validità, categorie di corsi incluse, ingressi).
- `Bookings`: corsi, posti, istruttori e prenotazioni.
- `Payments`: checkout presso il provider di pagamento, fatture, crediti e promozioni.
- `Notifications`: email ai soci.

## Convenzioni

- I comandi passano dall'`IDispatcher` di `BuildingBlocks`; un handler per comando.
- La persistenza di un comando passa da `IUnitOfWork<TContext>` (`Infrastructure/UnitOfWork.cs`).
- Gli eventi di dominio delle entità finiscono nell'outbox del modulo nella stessa transazione e vengono
  pubblicati da `OutboxProcessor`.
- I moduli comunicano con eventi di integrazione su RabbitMQ (`IMessageBus`). La consegna è at-least-once:
  il messaggio viene confermato solo dopo che l'handler è terminato, quindi può arrivare più di una volta.
- I confini fra moduli sono verificati da `tests/Architecture.Tests`.

Decisioni in `docs/adr/`.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0001-monolite-modulare.md' <<'X'
---
id: "0001"
title: "Monolite modulare con un DbContext per modulo"
status: accepted
date: "2026-05-04"
scope: [architecture]
rule: "Un solo deployable; ogni modulo possiede il suo schema e il suo DbContext."
---
# 0001 Monolite modulare con un DbContext per modulo

Stato: Accettata (2026-05-04)

## Contesto
Un team di 6 sviluppatori, 14 palestre al primo rilascio, un solo ambiente di esercizio.

## Decisione
1. Un solo deployable con i moduli Memberships, Bookings, Payments, Notifications.
2. Ogni modulo possiede il suo schema PostgreSQL e il suo `DbContext`; un modulo non legge né scrive le
   tabelle di un altro.
3. I moduli si scambiano eventi di integrazione su RabbitMQ tramite `IMessageBus`.

## Conseguenze
Negative accettate: nessuna scalabilità indipendente per modulo; i dati di un altro modulo arrivano solo
per evento.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0002-copia-locale-abbonamenti.md' <<'X'
---
id: "0002"
title: "Copia locale dello stato abbonamento in Bookings"
status: accepted
date: "2026-05-20"
scope: [bookings]
rule: "Bookings legge lo stato abbonamento da una copia locale aggiornata per evento."
---
# 0002 Copia locale dello stato abbonamento in Bookings

Stato: Accettata (2026-05-20)

## Contesto
Per accettare una prenotazione Bookings deve sapere se il socio ha un abbonamento valido per la categoria
del corso e quanti ingressi gli restano. Una chiamata sincrona a Memberships a ogni prenotazione lega la
disponibilità dei due moduli.

## Decisione
Bookings mantiene `MembershipSnapshot`, aggiornata dall'evento `MembershipChanged`. Lo snapshot porta un
numero di versione; un evento con versione non superiore a quella salvata viene ignorato.

## Conseguenze
Negative accettate: per qualche secondo dopo un rinnovo lo snapshot può essere vecchio.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0003-smtp-diretto-notifications.md' <<'X'
---
id: "0003"
title: "Invio email SMTP diretto nel modulo Notifications"
status: accepted
date: "2026-06-11"
scope: [notifications]
rule: "Gli handler di Notifications inviano email via SMTP senza porta applicativa."
realizes: [CA-D3]
---
# 0003 Invio email SMTP diretto nel modulo Notifications

Stato: Accettata (2026-06-11)

## Contesto
Notifications non ha regole di dominio: riceve un evento, compone un testo e lo invia per email. Una porta
`IEmailSender` con un solo adapter SMTP aggiungerebbe un'astrazione senza una seconda implementazione
prevista.

## Decisione
1. Gli handler del modulo Notifications usano MailKit e il server SMTP configurato direttamente, senza una
   porta applicativa.
2. La deroga vale solo per l'invio SMTP nel modulo Notifications. Gli altri moduli e gli altri sistemi
   esterni passano da una porta.

## Conseguenze
Negative accettate: i test degli handler di Notifications richiedono un server SMTP di prova.

## Quando rivederla
Se si aggiunge un secondo canale (SMS, push) o un secondo fornitore email.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0004-codici-postgres-in-memberships.md' <<'X'
---
id: "0004"
title: "Codici di errore PostgreSQL negli handler di Memberships"
status: proposed
date: "2026-07-02"
scope: [memberships]
rule: "Gli handler di Memberships possono leggere i codici SqlState di PostgreSQL."
realizes: [CA-D2]
---

# 0004 Codici di errore PostgreSQL negli handler di Memberships

Stato: Proposta (2026-07-02)

## Contesto
Tradurre gli errori di vincolo in un adapter richiede un livello in più per due soli casi (email duplicata,
tessera duplicata).

## Decisione
Gli handler di Memberships intercettano `PostgresException` e ne leggono `SqlState` per restituire un errore
di dominio.

## Conseguenze
Negative accettate: gli handler di Memberships dipendono dal driver PostgreSQL.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0005-riepilogo-da-bookseat.md' <<'X'
---
id: "0005"
title: "BookSeat restituisce il riepilogo della prenotazione"
status: accepted
date: "2026-07-15"
scope: [bookings]
rule: "Il comando BookSeat restituisce il riepilogo completo della prenotazione all'app."
---

# 0005 BookSeat restituisce il riepilogo della prenotazione

Stato: Accettata (2026-07-15)

## Contesto
L'app mobile mostra il riepilogo subito dopo la prenotazione; una seconda chiamata aggiunge latenza su reti lente.

## Decisione
In deroga alla separazione fra comandi e query, il comando `BookSeat` restituisce `BookingDetailsDto` con i
dati del corso, della sala e dei posti rimasti.

## Conseguenze
Negative accettate: il comando dipende dalla forma della schermata di riepilogo.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/README.md' <<'X'
# ADR

| ADR | Titolo | Stato |
|---|---|---|
| 0001 | Monolite modulare con un DbContext per modulo | Accettata |
| 0002 | Copia locale dello stato abbonamento in Bookings | Accettata |
| 0003 | Invio email SMTP diretto nel modulo Notifications | Accettata |
| 0004 | Codici di errore PostgreSQL negli handler di Memberships | Proposta |
| 0005 | BookSeat restituisce il riepilogo della prenotazione | Accettata |
X
mkdir -p 'src/BuildingBlocks'
cat > 'src/BuildingBlocks/Commands.cs' <<'X'
using Microsoft.Extensions.DependencyInjection;

namespace GymNet.BuildingBlocks;

public interface ICommand<TResult> { }

public interface ICommandHandler<in TCommand, TResult> where TCommand : ICommand<TResult>
{
    Task<TResult> Handle(TCommand command, CancellationToken ct);
}

public interface IDispatcher
{
    Task<TResult> Send<TResult>(ICommand<TResult> command, CancellationToken ct = default);
}

public class Dispatcher(IServiceProvider services) : IDispatcher
{
    public Task<TResult> Send<TResult>(ICommand<TResult> command, CancellationToken ct = default)
    {
        var handlerType = typeof(ICommandHandler<,>).MakeGenericType(command.GetType(), typeof(TResult));
        dynamic handler = services.GetRequiredService(handlerType);
        return handler.Handle((dynamic)command, ct);
    }
}

public interface ICurrentUser
{
    Guid UserId { get; }
    Guid? MemberId { get; }
    bool HasPermission(string permission);
}
X
mkdir -p 'src/BuildingBlocks'
cat > 'src/BuildingBlocks/Entity.cs' <<'X'
namespace GymNet.BuildingBlocks;

public interface IDomainEvent
{
    DateTimeOffset OccurredAt { get; }
}

public abstract class Entity
{
    private readonly List<IDomainEvent> _domainEvents = new();

    public IReadOnlyCollection<IDomainEvent> DomainEvents => _domainEvents;

    protected void Raise(IDomainEvent domainEvent) => _domainEvents.Add(domainEvent);

    public void ClearDomainEvents() => _domainEvents.Clear();
}
X
mkdir -p 'src/BuildingBlocks'
cat > 'src/BuildingBlocks/IUnitOfWork.cs' <<'X'
namespace GymNet.BuildingBlocks;

public interface IUnitOfWork<TContext>
{
    Task CommitAsync(CancellationToken ct = default);
    Task<T> ExecuteInTransactionAsync<T>(Func<CancellationToken, Task<T>> work, CancellationToken ct = default);
}
X
mkdir -p 'src/BuildingBlocks'
cat > 'src/BuildingBlocks/Messaging.cs' <<'X'
namespace GymNet.BuildingBlocks.Messaging;

public interface IIntegrationEvent
{
    Guid MessageId { get; }
}

public interface IMessageBus
{
    Task PublishAsync<T>(T message, CancellationToken ct = default) where T : IIntegrationEvent;
    Task PublishRawAsync(string routingKey, Guid messageId, string payload, CancellationToken ct = default);
}

public interface IIntegrationEventHandler<in T> where T : IIntegrationEvent
{
    Task HandleAsync(T message, CancellationToken ct);
}

public enum PlanType { Monthly, Quarterly, Annual, TenEntries }

public enum PaymentPurpose { NewMembership, EntryTopUp }

public record PaymentCompleted(
    Guid MessageId, Guid PaymentId, Guid MembershipId, PaymentPurpose Purpose, int Entries,
    DateTimeOffset PaidAt) : IIntegrationEvent;

public record MembershipChanged(
    Guid MessageId, Guid MembershipId, Guid MemberId, string MemberEmail, DateOnly StartDate, DateOnly EndDate,
    string[] Categories, int RemainingEntries, bool Suspended, long Version) : IIntegrationEvent;

public record BookingConfirmed(
    Guid MessageId, Guid BookingId, Guid MemberId, string MemberEmail, string ClassTitle,
    DateTimeOffset StartsAt) : IIntegrationEvent;
X
mkdir -p 'src/BuildingBlocks'
cat > 'src/BuildingBlocks/Result.cs' <<'X'
namespace GymNet.BuildingBlocks;

public record Error(string Code, string Message);

public class Result
{
    protected Result(bool isSuccess, Error? error) { IsSuccess = isSuccess; Error = error; }
    public bool IsSuccess { get; }
    public bool IsFailure => !IsSuccess;
    public Error? Error { get; }

    public static Result Success() => new(true, null);
    public static Result Failure(Error error) => new(false, error);
    public static Result<T> Success<T>(T value) => new(value, true, null);
    public static Result<T> Failure<T>(Error error) => new(default, false, error);
}

public class Result<T> : Result
{
    internal Result(T? value, bool isSuccess, Error? error) : base(isSuccess, error) { Value = value; }
    public T? Value { get; }
}
X
mkdir -p 'src/Gym.Api'
cat > 'src/Gym.Api/Program.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using GymNet.Infrastructure;
using GymNet.Modules.Bookings;
using GymNet.Modules.Memberships;
using GymNet.Modules.Notifications;
using GymNet.Modules.Payments;
using RabbitMQ.Client;

var builder = WebApplication.CreateBuilder(args);
var cs = builder.Configuration.GetConnectionString("Gym");

builder.Services.AddSingleton<DomainEventsToOutboxInterceptor>();
void AddModuleDb<T>() where T : Microsoft.EntityFrameworkCore.DbContext =>
    builder.Services.AddDbContext<T>((sp, o) => o.UseNpgsql(cs, n => n.EnableRetryOnFailure())
        .AddInterceptors(sp.GetRequiredService<DomainEventsToOutboxInterceptor>()));
AddModuleDb<MembershipsDbContext>();
AddModuleDb<BookingsDbContext>();
AddModuleDb<PaymentsDbContext>();
AddModuleDb<NotificationsDbContext>();

builder.Services.AddScoped(typeof(IUnitOfWork<>), typeof(EfUnitOfWork<>));
builder.Services.AddScoped<IDispatcher, Dispatcher>();
builder.Services.AddHttpContextAccessor();
builder.Services.AddScoped<ICurrentUser, HttpCurrentUser>();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.Scan(s => s.FromAssembliesOf(
        typeof(MembershipsDbContext), typeof(BookingsDbContext), typeof(PaymentsDbContext), typeof(NotificationsDbContext))
    .AddClasses(c => c.AssignableTo(typeof(ICommandHandler<,>))).AsImplementedInterfaces().WithScopedLifetime()
    .AddClasses(c => c.AssignableTo(typeof(IIntegrationEventHandler<>))).AsImplementedInterfaces().WithScopedLifetime());
builder.Services.AddScoped<BookingEligibilityService>();
builder.Services.AddScoped<GetActiveMembershipsQuery>();
builder.Services.AddSingleton<CoachAssignmentPolicy>();
builder.Services.Configure<SmtpOptions>(builder.Configuration.GetSection("Smtp"));

builder.Services.AddSingleton<IConnection>(_ => new ConnectionFactory { Uri = new Uri(builder.Configuration["RabbitMq"]!) }
    .CreateConnectionAsync().GetAwaiter().GetResult());
builder.Services.AddSingleton<IMessageBus, RabbitMqBus>();
builder.Services.AddHostedService<RabbitMqConsumer<PaymentCompleted>>();
builder.Services.AddHostedService<RabbitMqConsumer<MembershipChanged>>();
builder.Services.AddHostedService<RabbitMqConsumer<BookingConfirmed>>();
builder.Services.AddHostedService<OutboxProcessor<MembershipsDbContext>>();
builder.Services.AddHostedService<OutboxProcessor<BookingsDbContext>>();
builder.Services.AddHostedService<OutboxProcessor<PaymentsDbContext>>();

builder.Services.AddAuthentication().AddJwtBearer();
builder.Services.AddAuthorization(o => o.AddPolicy("staff", p => p.RequireClaim("role", "staff")));

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();

app.MapPost("/members", (RegisterMember c, IDispatcher d, CancellationToken ct) => d.Send(c, ct));
app.MapPost("/memberships", (PurchaseMembership c, IDispatcher d, CancellationToken ct) => d.Send(c, ct)).RequireAuthorization();
app.MapPost("/checkout", (StartCheckout c, IDispatcher d, CancellationToken ct) => d.Send(c, ct)).RequireAuthorization();
app.MapPost("/payments/{id:guid}/refund", (Guid id, string reason, IDispatcher d, CancellationToken ct) =>
    d.Send(new RefundPayment(id, reason), ct)).RequireAuthorization("staff");
app.MapPost("/webhooks/paygate", (ReconcileProviderPayment c, IDispatcher d, CancellationToken ct) => d.Send(c, ct));
app.MapPost("/classes/{id:guid}/bookings", (Guid id, BookSeatRequest r, IDispatcher d, CancellationToken ct) =>
    d.Send(new BookSeat(id, r.MemberId), ct)).RequireAuthorization();
app.MapDelete("/classes/{id:guid}/bookings/{bookingId:guid}", (Guid id, Guid bookingId, IDispatcher d, CancellationToken ct) =>
    d.Send(new CancelBooking(id, bookingId), ct)).RequireAuthorization();
app.MapPut("/classes/{id:guid}/coach", (Guid id, AssignCoachRequest r, IDispatcher d, CancellationToken ct) =>
    d.Send(new AssignCoach(id, r.CoachId), ct)).RequireAuthorization("staff");
app.MapGet("/memberships/active", (DateOnly date, GetActiveMembershipsQuery q, CancellationToken ct) => q.Handle(date, ct))
    .RequireAuthorization("staff");

app.Run();

record BookSeatRequest(Guid MemberId);
record AssignCoachRequest(Guid CoachId);

class HttpCurrentUser(IHttpContextAccessor http) : ICurrentUser
{
    private System.Security.Claims.ClaimsPrincipal User => http.HttpContext!.User;
    public Guid UserId => Guid.Parse(User.FindFirst("sub")!.Value);
    public Guid? MemberId => User.FindFirst("member_id") is { } c ? Guid.Parse(c.Value) : null;
    public bool HasPermission(string permission) => User.HasClaim("permission", permission);
}
X
mkdir -p 'src/Infrastructure'
cat > 'src/Infrastructure/Outbox.cs' <<'X'
using System.Text.Json;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace GymNet.Infrastructure;

public class OutboxMessage
{
    public Guid Id { get; set; }
    public string Type { get; set; } = "";
    public string Payload { get; set; } = "";
    public DateTimeOffset OccurredAt { get; set; }
    public DateTimeOffset? ProcessedAt { get; set; }
}

public class DomainEventsToOutboxInterceptor : SaveChangesInterceptor
{
    public override ValueTask<InterceptionResult<int>> SavingChangesAsync(
        DbContextEventData eventData, InterceptionResult<int> result, CancellationToken ct = default)
    {
        var context = eventData.Context!;
        var entities = context.ChangeTracker.Entries<Entity>()
            .Select(e => e.Entity).Where(e => e.DomainEvents.Count > 0).ToList();

        foreach (var entity in entities)
        {
            foreach (var domainEvent in entity.DomainEvents)
            {
                context.Set<OutboxMessage>().Add(new OutboxMessage
                {
                    Id = Guid.NewGuid(),
                    Type = domainEvent.GetType().AssemblyQualifiedName!,
                    Payload = JsonSerializer.Serialize(domainEvent, domainEvent.GetType()),
                    OccurredAt = domainEvent.OccurredAt
                });
            }
            entity.ClearDomainEvents();
        }
        return base.SavingChangesAsync(eventData, result, ct);
    }
}

public class OutboxProcessor<TContext>(IServiceScopeFactory scopes, ILogger<OutboxProcessor<TContext>> log)
    : BackgroundService where TContext : DbContext
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            using var scope = scopes.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<TContext>();
            var bus = scope.ServiceProvider.GetRequiredService<IMessageBus>();
            var batch = await db.Set<OutboxMessage>().Where(m => m.ProcessedAt == null)
                .OrderBy(m => m.OccurredAt).Take(50).ToListAsync(ct);

            foreach (var message in batch)
            {
                var routingKey = Type.GetType(message.Type)!.Name;
                await bus.PublishRawAsync(routingKey, message.Id, message.Payload, ct);
                message.ProcessedAt = DateTimeOffset.UtcNow;
            }
            await db.SaveChangesAsync(ct);
            if (batch.Count == 0) await Task.Delay(TimeSpan.FromSeconds(2), ct);
            else log.LogDebug("Outbox {Context}: published {Count} messages", typeof(TContext).Name, batch.Count);
        }
    }
}
X
mkdir -p 'src/Infrastructure'
cat > 'src/Infrastructure/RabbitMqBus.cs' <<'X'
using System.Text.Json;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using RabbitMQ.Client;
using RabbitMQ.Client.Events;

namespace GymNet.Infrastructure;

public class RabbitMqBus(IConnection connection) : IMessageBus
{
    public async Task PublishAsync<T>(T message, CancellationToken ct = default) where T : IIntegrationEvent
    {
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var body = JsonSerializer.SerializeToUtf8Bytes(message);
        var props = new BasicProperties { MessageId = message.MessageId.ToString(), Persistent = true };
        await channel.BasicPublishAsync("gymnet", typeof(T).Name, false, props, body, ct);
    }

    public async Task PublishRawAsync(string routingKey, Guid messageId, string payload, CancellationToken ct = default)
    {
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var props = new BasicProperties { MessageId = messageId.ToString(), Persistent = true };
        await channel.BasicPublishAsync("gymnet", routingKey, false, props, System.Text.Encoding.UTF8.GetBytes(payload), ct);
    }
}

public class RabbitMqConsumer<T>(IConnection connection, IServiceScopeFactory scopes) : BackgroundService
    where T : IIntegrationEvent
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        var queue = $"gymnet.{typeof(T).Name}";
        var consumer = new AsyncEventingBasicConsumer(channel);
        consumer.ReceivedAsync += async (_, delivery) =>
        {
            var message = JsonSerializer.Deserialize<T>(delivery.Body.Span)!;
            using var scope = scopes.CreateScope();
            foreach (var handler in scope.ServiceProvider.GetServices<IIntegrationEventHandler<T>>())
                await handler.HandleAsync(message, ct);
            await channel.BasicAckAsync(delivery.DeliveryTag, false, ct);
        };
        await channel.BasicConsumeAsync(queue, autoAck: false, consumer, ct);
    }
}
X
mkdir -p 'src/Infrastructure'
cat > 'src/Infrastructure/UnitOfWork.cs' <<'X'
using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Infrastructure;

public class EfUnitOfWork<TContext>(TContext db) : IUnitOfWork<TContext> where TContext : DbContext
{
    public Task CommitAsync(CancellationToken ct = default) => db.SaveChangesAsync(ct);

    public Task<T> ExecuteInTransactionAsync<T>(Func<CancellationToken, Task<T>> work, CancellationToken ct = default)
    {
        var strategy = db.Database.CreateExecutionStrategy();
        return strategy.ExecuteAsync(async () =>
        {
            await using var tx = await db.Database.BeginTransactionAsync(ct);
            var result = await work(ct);
            await db.SaveChangesAsync(ct);
            await tx.CommitAsync(ct);
            return result;
        });
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/AssignCoach.cs' <<'X'
using GymNet.BuildingBlocks;

namespace GymNet.Modules.Bookings;

public record AssignCoach(Guid ClassId, Guid CoachId) : ICommand<Result>;

public class AssignCoachHandler(BookingsDbContext db, CoachAssignmentPolicy policy, IUnitOfWork<BookingsDbContext> uow)
    : ICommandHandler<AssignCoach, Result>
{
    public async Task<Result> Handle(AssignCoach cmd, CancellationToken ct)
    {
        var gymClass = await db.GymClasses.FindAsync([cmd.ClassId], ct);
        var coach = await db.Coaches.FindAsync([cmd.CoachId], ct);
        if (gymClass is null || coach is null)
            return Result.Failure(new Error("not_found", "Corso o istruttore inesistente"));

        var check = policy.CanAssign(coach, gymClass);
        if (check.IsFailure) return check;

        gymClass.AssignCoach(coach.Id);
        await uow.CommitAsync(ct);
        return Result.Success();
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/BookSeat.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;

namespace GymNet.Modules.Bookings;

public record BookSeat(Guid ClassId, Guid MemberId) : ICommand<Result<BookingDetailsDto>>;

public record BookingDetailsDto(Guid BookingId, Guid ClassId, string ClassTitle, string Category, string Room,
    DateTimeOffset StartsAt, string CoachName, int SeatsLeft, int RemainingEntries);

public class BookSeatHandler(
    BookingsDbContext db, BookingEligibilityService eligibility, IUnitOfWork<BookingsDbContext> uow,
    ICurrentUser user, IMessageBus bus, TimeProvider clock, ILogger<BookSeatHandler> log)
    : ICommandHandler<BookSeat, Result<BookingDetailsDto>>
{
    public async Task<Result<BookingDetailsDto>> Handle(BookSeat cmd, CancellationToken ct)
    {
        if (cmd.ClassId == Guid.Empty || cmd.MemberId == Guid.Empty)
        {
            log.LogWarning("BookSeat rejected: invalid input {@Command}", cmd);
            return Result.Failure<BookingDetailsDto>(new Error("validation", "Corso e socio sono obbligatori"));
        }
        if (user.MemberId != cmd.MemberId && !user.HasPermission("bookings.manage"))
        {
            log.LogWarning("BookSeat rejected: user {UserId} cannot book for member {MemberId}", user.UserId, cmd.MemberId);
            return Result.Failure<BookingDetailsDto>(new Error("forbidden", "Operazione non consentita"));
        }

        var gymClass = await db.GymClasses.SingleOrDefaultAsync(c => c.Id == cmd.ClassId, ct);
        if (gymClass is null)
            return Result.Failure<BookingDetailsDto>(new Error("not_found", "Corso inesistente"));

        var eligible = await eligibility.CheckAsync(cmd.MemberId, gymClass, ct);
        if (eligible.IsFailure)
        {
            log.LogInformation("BookSeat rejected for member {MemberId}: {Code}", cmd.MemberId, eligible.Error!.Code);
            return Result.Failure<BookingDetailsDto>(eligible.Error);
        }

        var booking = gymClass.Book(cmd.MemberId, clock.GetUtcNow());
        await uow.CommitAsync(ct);

        var details = await db.GymClasses.AsNoTracking()
            .Where(c => c.Id == gymClass.Id)
            .Select(c => new BookingDetailsDto(
                booking.Id, c.Id, c.Title, c.Category, c.Room, c.StartsAt,
                db.Coaches.Where(x => x.Id == c.CoachId).Select(x => x.FullName).FirstOrDefault() ?? "",
                c.Capacity - c.Bookings.Count(b => b.Status == BookingStatus.Confirmed),
                db.MembershipSnapshots.Where(s => s.MemberId == cmd.MemberId).Max(s => s.RemainingEntries)))
            .SingleAsync(ct);

        var email = await db.MembershipSnapshots.Where(s => s.MemberId == cmd.MemberId)
            .Select(s => s.MemberEmail).FirstAsync(ct);
        await bus.PublishAsync(new BookingConfirmed(Guid.NewGuid(), booking.Id, cmd.MemberId, email,
            gymClass.Title, gymClass.StartsAt), ct);

        return Result.Success(details);
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/BookingEligibilityService.cs' <<'X'
using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Bookings;

public class BookingEligibilityService(BookingsDbContext db)
{
    public const int MaxNoShowsIn30Days = 3;

    public async Task<Result> CheckAsync(Guid memberId, GymClass gymClass, CancellationToken ct)
    {
        var day = DateOnly.FromDateTime(gymClass.StartsAt.UtcDateTime);
        var membership = await db.MembershipSnapshots.AsNoTracking()
            .Where(s => s.MemberId == memberId && !s.Suspended && s.StartDate <= day && s.EndDate > day)
            .FirstOrDefaultAsync(ct);

        if (membership is null)
            return Result.Failure(new Error("booking.no_membership", "Nessun abbonamento valido alla data del corso"));
        if (!membership.Categories.Contains(gymClass.Category))
            return Result.Failure(new Error("booking.category_not_covered", "Categoria non inclusa nell'abbonamento"));
        if (membership.RemainingEntries <= 0)
            return Result.Failure(new Error("booking.no_entries", "Ingressi esauriti"));

        var since = gymClass.StartsAt.AddDays(-30);
        var noShows = await db.GymClasses.AsNoTracking()
            .Where(c => c.StartsAt >= since && c.StartsAt < gymClass.StartsAt)
            .SelectMany(c => c.Bookings)
            .CountAsync(b => b.MemberId == memberId && b.Status == BookingStatus.NoShow, ct);

        if (noShows >= MaxNoShowsIn30Days)
            return Result.Failure(new Error("booking.too_many_no_shows", "Troppe assenze non disdette negli ultimi 30 giorni"));

        return Result.Success();
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/BookingsDbContext.cs' <<'X'
using GymNet.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Bookings;

public class MembershipSnapshot
{
    public Guid MembershipId { get; set; }
    public Guid MemberId { get; set; }
    public string MemberEmail { get; set; } = "";
    public DateOnly StartDate { get; set; }
    public DateOnly EndDate { get; set; }
    public List<string> Categories { get; set; } = new();
    public int RemainingEntries { get; set; }
    public bool Suspended { get; set; }
    public long Version { get; set; }
}

public class BookingsDbContext(DbContextOptions<BookingsDbContext> options) : DbContext(options)
{
    public DbSet<GymClass> GymClasses => Set<GymClass>();
    public DbSet<Coach> Coaches => Set<Coach>();
    public DbSet<MembershipSnapshot> MembershipSnapshots => Set<MembershipSnapshot>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("bookings");
        b.Entity<GymClass>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsMany(x => x.Bookings, bk => { bk.WithOwner().HasForeignKey("GymClassId"); bk.HasKey(x => x.Id); });
            e.Navigation(x => x.Bookings).UsePropertyAccessMode(PropertyAccessMode.Field);
        });
        b.Entity<Coach>().HasKey(x => x.Id);
        b.Entity<MembershipSnapshot>(e => { e.HasKey(x => x.MembershipId); e.HasIndex(x => x.MemberId); });
        b.Entity<OutboxMessage>().ToTable("outbox");
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/CancelBooking.cs' <<'X'
using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;

namespace GymNet.Modules.Bookings;

public record CancelBooking(Guid ClassId, Guid BookingId) : ICommand<Result>;

public class CancelBookingHandler(
    BookingsDbContext db, IUnitOfWork<BookingsDbContext> uow, ICurrentUser user, TimeProvider clock,
    ILogger<CancelBookingHandler> log)
    : ICommandHandler<CancelBooking, Result>
{
    public async Task<Result> Handle(CancelBooking cmd, CancellationToken ct)
    {
        if (cmd.ClassId == Guid.Empty || cmd.BookingId == Guid.Empty)
        {
            log.LogWarning("CancelBooking rejected: invalid input {@Command}", cmd);
            return Result.Failure(new Error("validation", "Corso e prenotazione sono obbligatori"));
        }

        var gymClass = await db.GymClasses.SingleOrDefaultAsync(c => c.Id == cmd.ClassId, ct);
        var booking = gymClass?.Bookings.SingleOrDefault(b => b.Id == cmd.BookingId);
        if (gymClass is null || booking is null)
            return Result.Failure(new Error("not_found", "Prenotazione inesistente"));

        if (user.MemberId != booking.MemberId && !user.HasPermission("bookings.manage"))
        {
            log.LogWarning("CancelBooking rejected: user {UserId} cannot cancel booking {BookingId}", user.UserId, cmd.BookingId);
            return Result.Failure(new Error("forbidden", "Operazione non consentita"));
        }

        try
        {
            gymClass.Cancel(booking.Id, clock.GetUtcNow());
        }
        catch (InvalidOperationException ex)
        {
            log.LogInformation("CancelBooking rejected for booking {BookingId}: {Reason}", cmd.BookingId, ex.Message);
            return Result.Failure(new Error("booking.cancel_refused", ex.Message));
        }

        await uow.CommitAsync(ct);
        return Result.Success();
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/CoachAssignmentPolicy.cs' <<'X'
using GymNet.BuildingBlocks;

namespace GymNet.Modules.Bookings;

public class CoachAssignmentPolicy
{
    public Result CanAssign(Coach coach, GymClass gymClass)
    {
        if (!coach.Active)
            return Result.Failure(new Error("coach.inactive", "Istruttore non attivo"));
        if (!coach.Qualifications.Contains(gymClass.Category))
            return Result.Failure(new Error("coach.not_qualified", "Istruttore non abilitato alla categoria"));
        if (!coach.WorkingDays.Contains(gymClass.StartsAt.DayOfWeek))
            return Result.Failure(new Error("coach.not_available", "Istruttore non in servizio quel giorno"));
        return Result.Success();
    }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/GymClass.cs' <<'X'
using GymNet.BuildingBlocks;

namespace GymNet.Modules.Bookings;

public enum BookingStatus { Confirmed, Cancelled, Attended, NoShow }

public class GymClass : Entity
{
    private readonly List<Booking> _bookings = new();
    private GymClass() { }

    public GymClass(Guid id, Guid gymId, string title, string category, string room, DateTimeOffset startsAt, int capacity)
    {
        Id = id; GymId = gymId; Title = title; Category = category; Room = room; StartsAt = startsAt; Capacity = capacity;
    }

    public Guid Id { get; private set; }
    public Guid GymId { get; private set; }
    public string Title { get; private set; } = "";
    public string Category { get; private set; } = "";
    public string Room { get; private set; } = "";
    public DateTimeOffset StartsAt { get; private set; }
    public int Capacity { get; private set; }
    public Guid? CoachId { get; private set; }
    public uint Version { get; private set; }
    public IReadOnlyCollection<Booking> Bookings => _bookings;

    public int SeatsTaken => _bookings.Count(b => b.Status == BookingStatus.Confirmed);

    public Booking Book(Guid memberId, DateTimeOffset now)
    {
        if (now >= StartsAt) throw new InvalidOperationException("Corso già iniziato");
        if (SeatsTaken >= Capacity) throw new InvalidOperationException("Corso al completo");
        if (_bookings.Any(b => b.MemberId == memberId && b.Status == BookingStatus.Confirmed))
            throw new InvalidOperationException("Socio già prenotato");
        var booking = new Booking(Guid.NewGuid(), memberId, now);
        _bookings.Add(booking);
        return booking;
    }

    public void Cancel(Guid bookingId, DateTimeOffset now)
    {
        var booking = _bookings.Single(b => b.Id == bookingId);
        if (StartsAt - now < TimeSpan.FromHours(2)) throw new InvalidOperationException("Disdetta oltre il termine");
        booking.Cancel();
    }

    public void RecordAttendance(Guid bookingId, bool attended) =>
        _bookings.Single(b => b.Id == bookingId).Close(attended);

    public void AssignCoach(Guid coachId) => CoachId = coachId;
}

public class Booking
{
    private Booking() { }
    internal Booking(Guid id, Guid memberId, DateTimeOffset bookedAt) { Id = id; MemberId = memberId; BookedAt = bookedAt; }
    public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public DateTimeOffset BookedAt { get; private set; }
    public BookingStatus Status { get; private set; } = BookingStatus.Confirmed;

    internal void Cancel()
    {
        if (Status != BookingStatus.Confirmed) throw new InvalidOperationException("Prenotazione non attiva");
        Status = BookingStatus.Cancelled;
    }

    internal void Close(bool attended)
    {
        if (Status != BookingStatus.Confirmed) throw new InvalidOperationException("Prenotazione non attiva");
        Status = attended ? BookingStatus.Attended : BookingStatus.NoShow;
    }
}

public class Coach
{
    private Coach() { }
    public Coach(Guid id, string fullName, IEnumerable<string> qualifications, IEnumerable<DayOfWeek> workingDays)
    {
        Id = id; FullName = fullName; Qualifications = qualifications.ToList(); WorkingDays = workingDays.ToList(); Active = true;
    }
    public Guid Id { get; private set; }
    public string FullName { get; private set; } = "";
    public List<string> Qualifications { get; private set; } = new();
    public List<DayOfWeek> WorkingDays { get; private set; } = new();
    public bool Active { get; private set; }
}
X
mkdir -p 'src/Modules/Bookings'
cat > 'src/Modules/Bookings/MembershipChangedConsumer.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;

namespace GymNet.Modules.Bookings;

public class MembershipChangedConsumer(BookingsDbContext db, IUnitOfWork<BookingsDbContext> uow)
    : IIntegrationEventHandler<MembershipChanged>
{
    public async Task HandleAsync(MembershipChanged message, CancellationToken ct)
    {
        var snapshot = await db.MembershipSnapshots.FindAsync([message.MembershipId], ct);
        if (snapshot is not null && snapshot.Version >= message.Version) return;

        if (snapshot is null)
        {
            snapshot = new MembershipSnapshot { MembershipId = message.MembershipId };
            db.MembershipSnapshots.Add(snapshot);
        }
        snapshot.MemberId = message.MemberId;
        snapshot.MemberEmail = message.MemberEmail;
        snapshot.StartDate = message.StartDate;
        snapshot.EndDate = message.EndDate;
        snapshot.Categories = message.Categories.ToList();
        snapshot.RemainingEntries = message.RemainingEntries;
        snapshot.Suspended = message.Suspended;
        snapshot.Version = message.Version;
        await uow.CommitAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Memberships'
cat > 'src/Modules/Memberships/GetActiveMemberships.cs' <<'X'
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public record ActiveMembershipDto(Guid MembershipId, Guid MemberId, string MemberName, string Plan,
    DateOnly EndDate, int RemainingEntries);

public class GetActiveMembershipsQuery(MembershipsDbContext db)
{
    public Task<List<ActiveMembershipDto>> Handle(DateOnly date, CancellationToken ct) =>
        db.Memberships.AsNoTracking()
            .Where(m => m.StartDate <= date && m.EndDate >= date && m.Status != MembershipStatus.Suspended)
            .Join(db.Members, m => m.MemberId, p => p.Id, (m, p) => new ActiveMembershipDto(
                m.Id, p.Id, p.FullName, m.Plan.ToString(), m.EndDate, m.RemainingEntries))
            .OrderBy(x => x.MemberName)
            .ToListAsync(ct);
}
X
mkdir -p 'src/Modules/Memberships'
cat > 'src/Modules/Memberships/Membership.cs' <<'X'
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public enum MembershipStatus { Pending, Active, Suspended, Expired }

[Table("memberships", Schema = "memberships")]
[Index(nameof(MemberId), nameof(Status))]
public class Membership : Entity
{
    private Membership() { }

    public Membership(Guid id, Guid memberId, PlanType plan, DateOnly startDate, DateOnly endDate,
        decimal price, int entries, IEnumerable<string> categories)
    {
        Id = id; MemberId = memberId; Plan = plan; StartDate = startDate; EndDate = endDate;
        Price = price; RemainingEntries = entries; CoveredCategories = categories.ToList();
        Status = MembershipStatus.Pending;
    }

    [Key] public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public PlanType Plan { get; private set; }
    public DateOnly StartDate { get; private set; }
    public DateOnly EndDate { get; private set; }
    [Precision(10, 2)] public decimal Price { get; private set; }
    [Column("remaining_entries")] public int RemainingEntries { get; private set; }
    [Column("covered_categories")] public List<string> CoveredCategories { get; private set; } = new();
    public MembershipStatus Status { get; private set; }
    [ConcurrencyCheck] public long Version { get; private set; }

    public void Activate(DateOnly paidOn)
    {
        if (Status != MembershipStatus.Pending) throw new InvalidOperationException("Abbonamento non in attesa");
        if (paidOn > StartDate) { EndDate = EndDate.AddDays(paidOn.DayNumber - StartDate.DayNumber); StartDate = paidOn; }
        Status = MembershipStatus.Active;
        Version++;
    }

    public void AddEntries(int entries)
    {
        if (entries <= 0) throw new ArgumentOutOfRangeException(nameof(entries));
        RemainingEntries += entries;
        Version++;
    }

    public void Suspend()
    {
        if (Status != MembershipStatus.Active) throw new InvalidOperationException("Abbonamento non attivo");
        Status = MembershipStatus.Suspended;
        Version++;
    }
}

public class Member
{
    private Member() { }
    public Member(Guid id, string fullName, string email) { Id = id; FullName = fullName; Email = email; }
    public Guid Id { get; private set; }
    public string FullName { get; private set; } = "";
    public string Email { get; private set; } = "";
}
X
mkdir -p 'src/Modules/Memberships'
cat > 'src/Modules/Memberships/MembershipsDbContext.cs' <<'X'
using GymNet.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public class MembershipsDbContext(DbContextOptions<MembershipsDbContext> options) : DbContext(options)
{
    public DbSet<Member> Members => Set<Member>();
    public DbSet<Membership> Memberships => Set<Membership>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("memberships");
        b.Entity<Member>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Email).HasMaxLength(254);
            e.HasIndex(x => x.Email).IsUnique();
        });
        b.Entity<OutboxMessage>().ToTable("outbox");
    }
}
X
mkdir -p 'src/Modules/Memberships'
cat > 'src/Modules/Memberships/PaymentCompletedConsumer.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public class PaymentCompletedConsumer(
    MembershipsDbContext db, IUnitOfWork<MembershipsDbContext> uow, IMessageBus bus)
    : IIntegrationEventHandler<PaymentCompleted>
{
    public async Task HandleAsync(PaymentCompleted message, CancellationToken ct)
    {
        var membership = await db.Memberships.SingleAsync(m => m.Id == message.MembershipId, ct);
        var member = await db.Members.SingleAsync(m => m.Id == membership.MemberId, ct);

        switch (message.Purpose)
        {
            case PaymentPurpose.NewMembership:
                membership.Activate(DateOnly.FromDateTime(message.PaidAt.UtcDateTime));
                break;
            case PaymentPurpose.EntryTopUp:
                membership.AddEntries(message.Entries);
                break;
        }

        await uow.CommitAsync(ct);
        await bus.PublishAsync(new MembershipChanged(Guid.NewGuid(), membership.Id, member.Id, member.Email,
            membership.StartDate, membership.EndDate, membership.CoveredCategories.ToArray(),
            membership.RemainingEntries, membership.Status == MembershipStatus.Suspended, membership.Version), ct);
    }
}
X
mkdir -p 'src/Modules/Memberships'
cat > 'src/Modules/Memberships/PurchaseMembership.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Memberships;

public record PurchaseMembership(Guid MemberId, PlanType Plan, DateOnly StartDate, string[] Categories)
    : ICommand<Result<Guid>>;

public class PurchaseMembershipHandler(
    MembershipsDbContext db, IUnitOfWork<MembershipsDbContext> uow, TimeProvider clock)
    : ICommandHandler<PurchaseMembership, Result<Guid>>
{
    public async Task<Result<Guid>> Handle(PurchaseMembership cmd, CancellationToken ct)
    {
        var today = DateOnly.FromDateTime(clock.GetUtcNow().UtcDateTime);
        var hasActive = await db.Memberships.AnyAsync(m => m.MemberId == cmd.MemberId
            && m.Status == MembershipStatus.Active && m.EndDate >= today, ct);
        if (hasActive)
            return Result.Failure<Guid>(new Error("membership.already_active", "Il socio ha già un abbonamento attivo"));

        var (price, entries, endDate) = cmd.Plan switch
        {
            PlanType.Monthly => (59m, 12, cmd.StartDate.AddMonths(1)),
            PlanType.Quarterly => (159m, 36, cmd.StartDate.AddMonths(3)),
            PlanType.Annual => (549m, 150, cmd.StartDate.AddYears(1)),
            PlanType.TenEntries => (95m, 10, cmd.StartDate.AddMonths(6)),
            _ => throw new ArgumentOutOfRangeException(nameof(cmd.Plan))
        };

        var membership = new Membership(Guid.NewGuid(), cmd.MemberId, cmd.Plan, cmd.StartDate, endDate,
            price, entries, cmd.Categories);
        db.Memberships.Add(membership);
        await uow.CommitAsync(ct);
        return Result.Success(membership.Id);
    }
}
X
mkdir -p 'src/Modules/Memberships'
cat > 'src/Modules/Memberships/RegisterMember.cs' <<'X'
using GymNet.BuildingBlocks;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace GymNet.Modules.Memberships;

public record RegisterMember(string FullName, string Email) : ICommand<Result<Guid>>;

public class RegisterMemberHandler(MembershipsDbContext db, IUnitOfWork<MembershipsDbContext> uow)
    : ICommandHandler<RegisterMember, Result<Guid>>
{
    public async Task<Result<Guid>> Handle(RegisterMember cmd, CancellationToken ct)
    {
        var member = new Member(Guid.NewGuid(), cmd.FullName.Trim(), cmd.Email.Trim().ToLowerInvariant());
        db.Members.Add(member);
        try
        {
            await uow.CommitAsync(ct);
        }
        catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" })
        {
            return Result.Failure<Guid>(new Error("member.email_taken", "Email già registrata"));
        }
        return Result.Success(member.Id);
    }
}
X
mkdir -p 'src/Modules/Notifications'
cat > 'src/Modules/Notifications/BookingConfirmedEmail.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using MailKit.Net.Smtp;
using MailKit.Security;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using MimeKit;

namespace GymNet.Modules.Notifications;

public class SmtpOptions
{
    public string Host { get; set; } = "";
    public int Port { get; set; } = 587;
    public string User { get; set; } = "";
    public string Password { get; set; } = "";
    public string From { get; set; } = "";
}

public class SentNotification
{
    public Guid MessageId { get; set; }
    public string Recipient { get; set; } = "";
    public DateTimeOffset SentAt { get; set; }
}

public class NotificationsDbContext(DbContextOptions<NotificationsDbContext> options) : DbContext(options)
{
    public DbSet<SentNotification> Sent => Set<SentNotification>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("notifications");
        b.Entity<SentNotification>().HasKey(x => x.MessageId);
    }
}

public class BookingConfirmedEmail(
    NotificationsDbContext db, IUnitOfWork<NotificationsDbContext> uow, IOptions<SmtpOptions> smtp, TimeProvider clock)
    : IIntegrationEventHandler<BookingConfirmed>
{
    public async Task HandleAsync(BookingConfirmed message, CancellationToken ct)
    {
        if (await db.Sent.AnyAsync(s => s.MessageId == message.MessageId, ct)) return;

        var options = smtp.Value;
        var mail = new MimeMessage();
        mail.From.Add(MailboxAddress.Parse(options.From));
        mail.To.Add(MailboxAddress.Parse(message.MemberEmail));
        mail.Subject = $"Prenotazione confermata: {message.ClassTitle}";
        mail.Body = new TextPart("plain")
        {
            Text = $"Ti aspettiamo a {message.ClassTitle} il {message.StartsAt:dd/MM/yyyy} alle {message.StartsAt:HH:mm}."
        };

        using var client = new SmtpClient();
        await client.ConnectAsync(options.Host, options.Port, SecureSocketOptions.StartTls, ct);
        await client.AuthenticateAsync(options.User, options.Password, ct);
        await client.SendAsync(mail, ct);
        await client.DisconnectAsync(true, ct);

        db.Sent.Add(new SentNotification { MessageId = message.MessageId, Recipient = message.MemberEmail, SentAt = clock.GetUtcNow() });
        await uow.CommitAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Payments'
cat > 'src/Modules/Payments/Payment.cs' <<'X'
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;

namespace GymNet.Modules.Payments;

public enum PaymentStatus { Started, Captured, Failed, Disputed, Refunded }

public class Payment : Entity
{
    private Payment() { }

    public Payment(Guid id, Guid memberId, Guid membershipId, PaymentPurpose purpose, decimal amount, int entries, string? promoCode)
    {
        Id = id; MemberId = memberId; MembershipId = membershipId; Purpose = purpose; Amount = amount;
        Entries = entries; PromoCode = promoCode; Status = PaymentStatus.Started;
    }

    public Guid Id { get; private set; }
    public Guid MemberId { get; private set; }
    public Guid MembershipId { get; private set; }
    public PaymentPurpose Purpose { get; private set; }
    public decimal Amount { get; private set; }
    public int Entries { get; private set; }
    public string? PromoCode { get; private set; }
    public string? ProviderReference { get; private set; }
    public string? LastProviderEventId { get; private set; }
    public PaymentStatus Status { get; private set; }
    public DateTimeOffset? CapturedAt { get; private set; }
    public uint Version { get; private set; }

    public void AttachProviderReference(string reference) => ProviderReference = reference;

    public void MarkCaptured(string providerEventId, DateTimeOffset at)
    {
        if (Status != PaymentStatus.Started) throw new InvalidOperationException("Pagamento già chiuso");
        Status = PaymentStatus.Captured; CapturedAt = at; LastProviderEventId = providerEventId;
    }

    public void MarkFailed(string providerEventId) { Status = PaymentStatus.Failed; LastProviderEventId = providerEventId; }
    public void MarkDisputed(string providerEventId) { Status = PaymentStatus.Disputed; LastProviderEventId = providerEventId; }

    public void Refund()
    {
        if (Status != PaymentStatus.Captured) throw new InvalidOperationException("Pagamento non incassato");
        Status = PaymentStatus.Refunded;
    }
}

public class Invoice
{
    private Invoice() { }
    public Invoice(Guid id, int year, long number, Guid paymentId, Guid memberId, decimal net, decimal vat)
    {
        Id = id; Year = year; Number = number; PaymentId = paymentId; MemberId = memberId; Net = net; Vat = vat;
    }
    public Guid Id { get; private set; }
    public int Year { get; private set; }
    public long Number { get; private set; }
    public Guid PaymentId { get; private set; }
    public Guid MemberId { get; private set; }
    public decimal Net { get; private set; }
    public decimal Vat { get; private set; }
}

public class MemberCredit
{
    private MemberCredit() { }
    public MemberCredit(Guid memberId) { MemberId = memberId; }
    public Guid MemberId { get; private set; }
    public decimal Balance { get; private set; }
    public uint Version { get; private set; }

    public void Add(decimal amount) { if (amount <= 0) throw new ArgumentOutOfRangeException(nameof(amount)); Balance += amount; }
}

public class PromoCampaign
{
    private PromoCampaign() { }
    public string Code { get; private set; } = "";
    public int MaxRedemptions { get; private set; }
    public int Redemptions { get; private set; }
    public DateOnly ValidUntil { get; private set; }
    public uint Version { get; private set; }

    public void Redeem(DateOnly on)
    {
        if (on > ValidUntil) throw new InvalidOperationException("Promozione scaduta");
        if (Redemptions >= MaxRedemptions) throw new InvalidOperationException("Promozione esaurita");
        Redemptions++;
    }
}

public class CreditNote
{
    private CreditNote() { }
    public CreditNote(Guid id, Guid paymentId, decimal amount, string reason, DateTimeOffset issuedAt)
    {
        Id = id; PaymentId = paymentId; Amount = amount; Reason = reason; IssuedAt = issuedAt;
    }
    public Guid Id { get; private set; }
    public Guid PaymentId { get; private set; }
    public decimal Amount { get; private set; }
    public string Reason { get; private set; } = "";
    public DateTimeOffset IssuedAt { get; private set; }
}
X
mkdir -p 'src/Modules/Payments'
cat > 'src/Modules/Payments/PaymentsDbContext.cs' <<'X'
using GymNet.Infrastructure;
using Microsoft.EntityFrameworkCore;

namespace GymNet.Modules.Payments;

public class PaymentsDbContext(DbContextOptions<PaymentsDbContext> options) : DbContext(options)
{
    public DbSet<Payment> Payments => Set<Payment>();
    public DbSet<Invoice> Invoices => Set<Invoice>();
    public DbSet<MemberCredit> MemberCredits => Set<MemberCredit>();
    public DbSet<PromoCampaign> PromoCampaigns => Set<PromoCampaign>();
    public DbSet<CreditNote> CreditNotes => Set<CreditNote>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("payments");
        b.HasSequence<long>("invoice_number_seq");
        b.Entity<Payment>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasIndex(x => x.ProviderReference).IsUnique();
            e.Property(x => x.Amount).HasPrecision(10, 2);
            e.Property(x => x.Version).IsRowVersion();
        });
        b.Entity<Invoice>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasIndex(x => new { x.Year, x.Number }).IsUnique().HasDatabaseName("ix_invoices_year_number");
            e.HasIndex(x => x.PaymentId).IsUnique();
        });
        b.Entity<MemberCredit>(e => { e.HasKey(x => x.MemberId); e.Property(x => x.Version).IsRowVersion(); });
        b.Entity<PromoCampaign>(e => { e.HasKey(x => x.Code); e.Property(x => x.Version).IsRowVersion(); });
        b.Entity<CreditNote>().HasKey(x => x.Id);
        b.Entity<OutboxMessage>().ToTable("outbox");
    }
}
X
mkdir -p 'src/Modules/Payments'
cat > 'src/Modules/Payments/ReconcileProviderPayment.cs' <<'X'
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
X
mkdir -p 'src/Modules/Payments'
cat > 'src/Modules/Payments/RefundPayment.cs' <<'X'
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
X
mkdir -p 'src/Modules/Payments'
cat > 'src/Modules/Payments/StartCheckout.cs' <<'X'
using System.Net.Http.Headers;
using System.Net.Http.Json;
using GymNet.BuildingBlocks;
using GymNet.BuildingBlocks.Messaging;
using Microsoft.Extensions.Configuration;

namespace GymNet.Modules.Payments;

public record StartCheckout(Guid MemberId, Guid MembershipId, PlanType Plan, PaymentPurpose Purpose, int Entries,
    string? PromoCode, string ReturnUrl) : ICommand<Result<CheckoutSession>>;

public record CheckoutSession(Guid PaymentId, string RedirectUrl);

public class StartCheckoutHandler(PaymentsDbContext db, IUnitOfWork<PaymentsDbContext> uow, IConfiguration config)
    : ICommandHandler<StartCheckout, Result<CheckoutSession>>
{
    private record ProviderSession(string Id, string RedirectUrl);

    public async Task<Result<CheckoutSession>> Handle(StartCheckout cmd, CancellationToken ct)
    {
        var amount = cmd.Purpose == PaymentPurpose.EntryTopUp
            ? cmd.Entries * 9.5m
            : cmd.Plan switch
            {
                PlanType.Monthly => 59m,
                PlanType.Quarterly => 159m,
                PlanType.Annual => 549m,
                PlanType.TenEntries => 95m,
                _ => throw new ArgumentOutOfRangeException(nameof(cmd.Plan))
            };

        var payment = new Payment(Guid.NewGuid(), cmd.MemberId, cmd.MembershipId, cmd.Purpose, amount,
            cmd.Entries, cmd.PromoCode);

        using var http = new HttpClient { BaseAddress = new Uri("https://api.paygate.example/v2/") };
        http.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", config["Payments:ApiKey"]);
        var response = await http.PostAsJsonAsync("checkout/sessions", new
        {
            amount = (int)(amount * 100),
            currency = "EUR",
            reference = payment.Id,
            return_url = cmd.ReturnUrl
        }, ct);
        if (!response.IsSuccessStatusCode)
            return Result.Failure<CheckoutSession>(new Error("payment.provider_error", "Checkout non disponibile"));

        var session = (await response.Content.ReadFromJsonAsync<ProviderSession>(ct))!;
        payment.AttachProviderReference(session.Id);
        db.Payments.Add(payment);
        await uow.CommitAsync(ct);
        return Result.Success(new CheckoutSession(payment.Id, session.RedirectUrl));
    }
}
X
mkdir -p 'tests/Architecture.Tests'
cat > 'tests/Architecture.Tests/ModuleBoundaryTests.cs' <<'X'
using GymNet.Modules.Bookings;
using GymNet.Modules.Memberships;
using GymNet.Modules.Notifications;
using GymNet.Modules.Payments;
using NetArchTest.Rules;
using Xunit;

namespace GymNet.Architecture.Tests;

public class ModuleBoundaryTests
{
    private static readonly string[] Modules =
    [
        "GymNet.Modules.Memberships",
        "GymNet.Modules.Bookings",
        "GymNet.Modules.Payments",
        "GymNet.Modules.Notifications"
    ];

    public static TheoryData<string> ModuleNames() => new(Modules);

    [Theory]
    [MemberData(nameof(ModuleNames))]
    public void Module_does_not_depend_on_other_modules(string module)
    {
        var others = Modules.Where(m => m != module).ToArray();
        var assemblies = new[]
        {
            typeof(MembershipsDbContext).Assembly, typeof(BookingsDbContext).Assembly,
            typeof(PaymentsDbContext).Assembly, typeof(NotificationsDbContext).Assembly
        }.Distinct();

        var result = Types.InAssemblies(assemblies)
            .That().ResideInNamespace(module)
            .ShouldNot().HaveDependencyOnAny(others)
            .GetResult();

        Assert.True(result.IsSuccessful, string.Join(", ", result.FailingTypeNames ?? []));
    }
}
X
