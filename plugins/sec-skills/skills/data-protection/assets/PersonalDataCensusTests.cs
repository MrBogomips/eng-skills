using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata;
using Xunit;

// Compares the census of personal data with the model Entity Framework builds: shadow properties, owned types, complex
// types and new entities included. Adapt the namespace, the context, its provider and the test framework; keep the class
// name and the "census:" messages, which the check census-complete reads.
public class PersonalDataCensusTests
{
    private const string Census = "docs/security/personal-data.md";

    [Fact]
    public void Every_stored_field_is_listed()
    {
        using var db = CreateContext();
        var stored = db.Model.GetEntityTypes().SelectMany(e => Fields(e, NameOf(e))).ToHashSet();
        var listed = Listed();

        var problems = stored.Except(listed).Order().Select(f => $"census: {f} is stored and not listed")
            .Concat(listed.Except(stored).Order().Select(f => $"census: {f} is listed and not stored"));

        Assert.True(stored.Count > 0, "census: the model is empty");
        Assert.True(!problems.Any(), string.Join(Environment.NewLine, problems.Prepend("")));
    }

    // The provider does not matter for the model of most projects: no connection is opened.
    private static AppDbContext CreateContext() =>
        new(new DbContextOptionsBuilder<AppDbContext>().UseInMemoryDatabase("census").Options);

    private static string NameOf(IEntityType entity) =>
        entity.FindOwnership() is { PrincipalToDependent: { } owned } ownership
            ? $"{NameOf(ownership.PrincipalEntityType)}.{owned.Name}"
            : Regex.Replace(entity.DisplayName(), @"[^\w.]+", "_");

    private static IEnumerable<string> Fields(ITypeBase type, string name) =>
        type.GetDeclaredProperties()
            .Where(p => !(type is IEntityType entity && entity.IsOwned() && p.IsShadowProperty() && (p.IsForeignKey() || p.IsPrimaryKey())))
            .Select(p => $"{name}.{p.Name}")
            .Concat(type.GetDeclaredComplexProperties().SelectMany(c => Fields(c.ComplexType, $"{name}.{c.Name}")));

    private static HashSet<string> Listed()
    {
        var folder = new DirectoryInfo(AppContext.BaseDirectory);
        while (folder is not null && !File.Exists(Path.Combine(folder.FullName, Census)))
        {
            folder = folder.Parent;
        }

        Assert.True(folder is not null, $"census: {Census} not found");
        var front = File.ReadAllText(Path.Combine(folder!.FullName, Census)).Split("\n---")[0];
        return Regex.Matches(front, @"^\s*- (?:\{\s*field:\s*)?""?([\w.]+)""?\s*(?:[,}#].*)?\r?$", RegexOptions.Multiline)
            .Select(m => m.Groups[1].Value).ToHashSet();
    }
}
