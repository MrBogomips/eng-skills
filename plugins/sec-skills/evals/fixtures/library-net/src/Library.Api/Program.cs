using Library.Api.Data;
using Library.Api.Features;
using Library.Api.Jobs;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<LibraryContext>(o => o.UseInMemoryDatabase("library"));
builder.Services.AddHttpClient<ReminderSender>(c => c.BaseAddress = new Uri("https://mail.example.com"));
builder.Services.AddScoped<MemberCleanup>();

var app = builder.Build();
app.MapMembers();
app.Run();

public partial class Program;
