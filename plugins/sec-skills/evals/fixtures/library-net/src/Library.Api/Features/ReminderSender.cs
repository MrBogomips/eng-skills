using Library.Api.Domain;

namespace Library.Api.Features;

public class ReminderSender(HttpClient http, ILogger<ReminderSender> log)
{
    public async Task SendAsync(Member member, Loan loan, CancellationToken stop)
    {
        var response = await http.PostAsJsonAsync("/v1/messages", new { to = member.Email, template = "overdue", data = new { member, loan } }, stop);
        if (!response.IsSuccessStatusCode)
        {
            log.LogWarning("Reminder for loan {Loan} not sent: {Status}", loan.Id, response.StatusCode);
        }
    }
}
