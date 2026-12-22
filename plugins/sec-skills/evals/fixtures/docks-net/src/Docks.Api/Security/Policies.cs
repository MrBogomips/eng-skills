using Microsoft.AspNetCore.Authorization;

namespace Docks.Api.Security;

public static class Policies
{
    public const string AppointmentsRead = "appointments.read";
    public const string AppointmentsBook = "appointments.book";
    public const string AppointmentsCancel = "appointments.cancel";
    public const string GatesManage = "gates.manage";

    public static void Register(AuthorizationOptions options)
    {
        options.AddPolicy(AppointmentsRead, p => p.RequireRole("carrier", "clerk", "yard-manager"));
        options.AddPolicy(AppointmentsBook, p => p.RequireRole("carrier", "clerk"));
        options.AddPolicy(AppointmentsCancel, p => p.RequireRole("carrier", "clerk"));
        options.AddPolicy(GatesManage, p => p.RequireRole("yard-manager"));
    }
}
