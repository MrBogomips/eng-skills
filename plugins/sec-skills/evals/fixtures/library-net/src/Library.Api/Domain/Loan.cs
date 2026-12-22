namespace Library.Api.Domain;

public class Loan
{
    public Guid Id { get; set; }
    public Guid MemberId { get; set; }
    public string BookTitle { get; set; } = "";
    public string Shelf { get; set; } = "";
    public DateOnly DueOn { get; set; }
    public bool Returned { get; set; }
}
