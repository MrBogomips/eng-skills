namespace Library.Api.Domain;

/// <summary>What happened at the desk, for the monthly statistics.</summary>
public class DeskEvent
{
    public long Id { get; set; }
    public DateTimeOffset At { get; set; }
    public string Kind { get; set; } = "";
    public string Who { get; set; } = "";
    public string Payload { get; set; } = "";
}
