using GymNet.BuildingBlocks.Abstractions;
using GymNet.Infrastructure;
using GymNet.Modules.Bookings;
using GymNet.Modules.Memberships;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddHttpContextAccessor();
builder.Services.AddScoped<ICurrentUser, HttpCurrentUser>();
builder.Services.AddAuthentication().AddJwtBearer();
builder.Services.AddAuthorization();

builder.Services.AddBuildingBlocks(builder.Configuration);
builder.Services.AddMembershipsModule(builder.Configuration);
builder.Services.AddBookingsModule(builder.Configuration);

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();

app.MapBookingsEndpoints();

app.Run();

sealed class HttpCurrentUser(IHttpContextAccessor http) : ICurrentUser
{
    private System.Security.Claims.ClaimsPrincipal User => http.HttpContext!.User;
    public Guid UserId => Guid.Parse(User.FindFirst("sub")!.Value);
    public Guid? MemberId => User.FindFirst("member_id") is { } claim ? Guid.Parse(claim.Value) : null;
    public bool HasPermission(string permission) => User.HasClaim("permission", permission);
}
