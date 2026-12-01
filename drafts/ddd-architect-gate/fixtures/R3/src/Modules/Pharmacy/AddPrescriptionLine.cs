namespace VetNet.Modules.Pharmacy;

public record AddPrescriptionLine(Guid PrescriptionId, string DrugCode, decimal Dose, string Unit, int Days);

public class AddPrescriptionLineHandler(PharmacyDbContext db)
{
    public async Task Handle(AddPrescriptionLine cmd, CancellationToken ct)
    {
        db.PrescriptionLines.Add(new PrescriptionLine(cmd.PrescriptionId, cmd.DrugCode, cmd.Dose, cmd.Unit, cmd.Days));
        await db.SaveChangesAsync(ct);
    }
}
