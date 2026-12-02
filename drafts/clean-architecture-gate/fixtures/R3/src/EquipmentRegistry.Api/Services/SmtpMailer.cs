using System.Net;
using System.Net.Mail;

namespace EquipmentRegistry.Api.Services;

public class SmtpMailer(string host, int port, string from, string user, string password)
{
    public async Task SendAsync(string to, string subject, string body, CancellationToken ct)
    {
        using var client = new SmtpClient(host, port) { EnableSsl = true, Credentials = new NetworkCredential(user, password) };
        using var message = new MailMessage(from, to, subject, body);
        await client.SendMailAsync(message, ct);
    }
}
