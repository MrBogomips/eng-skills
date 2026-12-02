using GymNet.BuildingBlocks;

namespace GymNet.Modules.Bookings;

public class CoachAssignmentPolicy
{
    public Result CanAssign(Coach coach, GymClass gymClass)
    {
        if (!coach.Active)
            return Result.Failure(new Error("coach.inactive", "Istruttore non attivo"));
        if (!coach.Qualifications.Contains(gymClass.Category))
            return Result.Failure(new Error("coach.not_qualified", "Istruttore non abilitato alla categoria"));
        if (!coach.WorkingDays.Contains(gymClass.StartsAt.DayOfWeek))
            return Result.Failure(new Error("coach.not_available", "Istruttore non in servizio quel giorno"));
        return Result.Success();
    }
}
