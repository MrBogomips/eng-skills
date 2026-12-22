using Docks.Api.Application;
using Docks.Api.Data;
using Docks.Api.Endpoints;
using Docks.Api.Security;
using Microsoft.AspNetCore.Authentication.JwtBearer;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.Authority = builder.Configuration["Auth:Authority"];
        options.TokenValidationParameters.ValidateAudience = false;
        options.TokenValidationParameters.RoleClaimType = "roles";
    });
builder.Services.AddAuthorization(Policies.Register);
builder.Services.AddControllers();
builder.Services.AddSingleton<AppointmentStore>();
builder.Services.AddScoped<AppointmentService>();

var app = builder.Build();

app.UseAuthentication();
app.UseAuthorization();

app.MapGet("/health", () => Results.Ok("up"));
app.MapAppointments();
app.MapControllers();

app.Run();

public partial class Program;
