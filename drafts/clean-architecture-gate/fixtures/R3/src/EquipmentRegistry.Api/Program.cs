using EquipmentRegistry.Api.Data;
using EquipmentRegistry.Api.Reports;
using EquipmentRegistry.Api.Services;
using Microsoft.EntityFrameworkCore;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddDbContext<AppDbContext>(o => o.UseNpgsql(builder.Configuration.GetConnectionString("Registry")));
builder.Services.AddKeyedSingleton("archive", (_, _) =>
    NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Archive")!));

builder.Services.AddScoped<ITicketService, TicketService>();
builder.Services.AddScoped<IEquipmentStore, EfEquipmentStore>();
builder.Services.AddKeyedScoped<IEquipmentStore, ArchivedEquipmentStore>("archive");
builder.Services.AddSingleton<ReportExporter>(_ =>
    builder.Configuration["Reports:Format"] == "pdf" ? new PdfReportExporter() : new ReportExporter());
builder.Services.AddScoped<MonthlyReportJob>();
builder.Services.AddHostedService<MaintenanceScheduler>();

var app = builder.Build();
app.MapControllers();
app.MapPost("/api/reports/{year:int}/{month:int}", async (int year, int month, MonthlyReportJob job, CancellationToken ct) =>
    Results.Ok(new { path = await job.RunAsync(new DateOnly(year, month, 1), ct) }));
app.Run();
