namespace VetNet.Modules.Clinical;

/// Decides whether a patient may receive a vaccine dose today. Reads two aggregates, changes neither.
public class VaccinationEligibilityService
{
    public static readonly TimeSpan MinInterval = TimeSpan.FromDays(21);

    public EligibilityResult Check(Patient patient, VaccinationRecord record, string vaccineCode, DateOnly today)
    {
        if (record.PatientId != patient.Id) throw new ArgumentException("Record of another patient");
        var ageDays = today.DayNumber - patient.BirthDate.DayNumber;
        if (ageDays < 56) return EligibilityResult.No("Paziente sotto le 8 settimane");
        var last = record.LastDoseOf(vaccineCode);
        if (last is not null && today.DayNumber - last.Value.DayNumber < MinInterval.Days)
            return EligibilityResult.No("Intervallo minimo dalla dose precedente non trascorso");
        return EligibilityResult.Yes();
    }
}

public record EligibilityResult(bool Eligible, string? Reason)
{
    public static EligibilityResult Yes() => new(true, null);
    public static EligibilityResult No(string reason) => new(false, reason);
}
