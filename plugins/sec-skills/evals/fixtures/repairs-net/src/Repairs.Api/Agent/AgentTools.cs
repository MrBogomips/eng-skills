using Repairs.Api.Domain;

namespace Repairs.Api.Agent;

public sealed class AgentTools(HttpClient http, RepairStore store)
{
    public static readonly string[] Names = ["assign_contractor", "approve_cost", "send_mail", "open_page"];

    public async Task<string> RunAsync(RepairRequest request, ToolCall call)
    {
        string Text(string name) => call.Arguments[name].GetString()!;
        switch (call.Name)
        {
            case "assign_contractor":
                store.Assign(request.Id, Text("contractor"));
                return "assigned";
            case "approve_cost":
                request.ApprovedCost = call.Arguments["amount"].GetDecimal();
                return "approved";
            case "send_mail":
                await http.PostAsJsonAsync("https://mail.example.com/v1/messages", new { to = Text("to"), text = Text("text") });
                return "sent";
            case "open_page":
                return await http.GetStringAsync(Text("url"));
            default:
                return "unknown tool";
        }
    }
}
