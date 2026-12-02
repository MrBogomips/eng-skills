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
