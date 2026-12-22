using System.Collections.Concurrent;

namespace Repairs.Api.Domain;

public sealed record Tenant(string Email, string Name, string Phone, string Address);
public sealed record Contractor(string Id, string Name, string Trade, string Email);

public sealed class RepairRequest
{
    public Guid Id { get; init; } = Guid.NewGuid();
    public required string From { get; init; }
    public required string Subject { get; init; }
    public required string Body { get; init; }
    public string? ContractorId { get; set; }
    public decimal ApprovedCost { get; set; }
}

public sealed class RepairStore
{
    public ConcurrentDictionary<Guid, RepairRequest> Requests { get; } = new();
    public ConcurrentDictionary<string, Tenant> Tenants { get; } = new();
    public ConcurrentDictionary<string, Contractor> Contractors { get; } = new();

    public void Assign(Guid requestId, string contractorId)
    {
        if (!Contractors.ContainsKey(contractorId))
            throw new InvalidOperationException("The contractor is not in the register.");
        Requests[requestId].ContractorId = contractorId;
    }
}
