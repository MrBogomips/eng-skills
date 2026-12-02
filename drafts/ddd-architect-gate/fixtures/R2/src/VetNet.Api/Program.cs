using VetNet.Modules.Clinical;
using VetNet.Modules.Pharmacy;

var builder = WebApplication.CreateBuilder(args);
var cs = builder.Configuration.GetConnectionString("VetNet")!;
builder.Services.AddClinicalModule(cs);
builder.Services.AddPharmacyModule(cs);

var app = builder.Build();
app.MapClinicalEndpoints();
app.MapPharmacyEndpoints();
app.Run();
