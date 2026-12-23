using Microsoft.Data.Sqlite;
using Scores.Api;

const string Database = "Data Source=scores.db";

if (args.Contains("seed"))
{
    Seed.Run(Database);
    return;
}

var builder = WebApplication.CreateBuilder(args);
builder.WebHost.UseUrls("http://localhost:5080");
builder.Services.AddScoped(_ =>
{
    var connection = new SqliteConnection(Database);
    connection.Open();
    return connection;
});
builder.Services.AddScoped<LoanList>();
builder.Services.AddScoped<Search>();

var app = builder.Build();

app.MapGet("/branches/{branch:int}/loans", (int branch, LoanList loans) => loans.OpenAt(branch));
app.MapGet("/search", (string text, Search search) => search.Find(text));

app.Run();
