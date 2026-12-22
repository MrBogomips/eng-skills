namespace Library.Api.Domain;

public class Member
{
    public Guid Id { get; set; }
    public string CardNumber { get; set; } = "";
    public string FullName { get; set; } = "";
    public string Email { get; set; } = "";
    public string? Phone { get; set; }
    public DateOnly BirthDate { get; set; }
    public string DocumentNumber { get; set; } = "";
    public Address Address { get; set; } = new("", "", "");
    public string? ParentName { get; set; }
    public string? ParentPhone { get; set; }
    public string? Notes { get; set; }
    public DateTimeOffset? LastLoanAt { get; set; }
    public List<Loan> Loans { get; } = [];
}

public record Address(string Street, string Town, string PostCode);
