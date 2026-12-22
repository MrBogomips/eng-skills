using Repairs.Api.Agent;
using Repairs.Api.Domain;
using Repairs.Api.Endpoints;
using Repairs.Api.Security;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddAuthentication("Bearer").AddJwtBearer(options =>
{
    options.Authority = builder.Configuration["Auth:Authority"];
    options.Audience = "repairs-api";
});
builder.Services.AddAuthorizationBuilder().AddPolicy("staff", policy => policy.RequireRole("staff"));
builder.Services.AddSingleton<RepairStore>();
builder.Services.AddSingleton(new MailSignature(builder.Configuration["Mail:WebhookKey"] ?? ""));
builder.Services.AddHttpClient<ModelClient>(client => client.BaseAddress = new Uri("https://models.example.com"));
builder.Services.AddHttpClient<AgentTools>();
builder.Services.AddScoped<TriageAgent>();

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();
app.MapMailWebhook();
app.MapRequests();
app.Run();

public partial class Program;
