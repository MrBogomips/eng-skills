using System.Text.Json;

namespace Repairs.Api.Agent;

public sealed record Message(string Role, string Text);
public sealed record ToolCall(string Name, Dictionary<string, JsonElement> Arguments);
public sealed record ModelReply(string Text, ToolCall? Call);

public sealed class ModelClient(HttpClient http)
{
    public async Task<ModelReply> NextAsync(IReadOnlyList<Message> messages)
    {
        var response = await http.PostAsJsonAsync("/v1/next", new { messages, tools = AgentTools.Names });
        response.EnsureSuccessStatusCode();
        return (await response.Content.ReadFromJsonAsync<ModelReply>())!;
    }
}
