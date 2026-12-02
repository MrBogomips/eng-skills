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
