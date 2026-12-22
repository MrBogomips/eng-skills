using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata;
using Xunit;

// Compares the census of personal data with the model Entity Framework builds: shadow properties, owned types, complex
// types and new entities included. To adapt: the namespace, the census path (the same as `census` in the tailoring),
// the contexts in Models() and the test framework. When the registration of a context adds to its model (ASP.NET Core
// Identity options, interceptors, extensions), take the context from the application's services instead of building it here.
public class PersonalDataCensusTests
{
    private const string Census = "docs/security/personal-data.md";

    // One entry per context. With more than one, give each a prefix, such as "Billing.", used in the census too.
    private static IEnumerable<(string Prefix, DbContext Context)> Models()
    {
        yield return ("", new AppDbContext(new DbContextOptionsBuilder<AppDbContext>().UseInMemoryDatabase("census").Options));
    }

    [Fact]
    public void Every_stored_field_is_listed()
    {
        var stored = Models().SelectMany(m => Stored(m.Prefix, m.Context)).Order().ToList();
        // The check census-complete names this file, to know what the test saw.
        if (Environment.GetEnvironmentVariable("SEC_SKILLS_STORED_FIELDS") is { Length: > 0 } file)
        {
            File.WriteAllLines(file, stored);
        }

        var listed = Listed();
        var problems = stored.Except(listed).Select(f => $"census: {f} is stored and not listed")
            .Concat(listed.Except(stored).Select(f => $"census: {f} is listed and not stored"));

        Assert.NotEmpty(stored);
        Assert.True(!problems.Any(), string.Join(Environment.NewLine, problems.Prepend("")));
    }

    [Fact]
    public void Every_context_is_compared()
    {
        var compared = Models().Select(m => { using (m.Context) { return m.Context.GetType(); } }).ToList();
        var missing = compared.Select(t => t.Assembly).Distinct().SelectMany(a => a.GetTypes())
            .Where(t => typeof(DbContext).IsAssignableFrom(t) && !t.IsAbstract).Except(compared);

        Assert.True(!missing.Any(), $"census: add to Models(): {string.Join(", ", missing.Select(t => t.FullName))}");
    }

    private static List<string> Stored(string prefix, DbContext context)
    {
        using (context)
        {
            var entities = context.Model.GetEntityTypes().ToList();
            var shared = entities.Where(e => !e.IsOwned()).GroupBy(ShortName).Where(g => g.Count() > 1).Select(g => g.Key).ToHashSet();
            return entities.SelectMany(e => Fields(e, prefix + NameOf(e, shared))).ToList();
        }
    }

    // Two entities whose classes have the same name are told apart by their namespace.
    private static string NameOf(IEntityType entity, HashSet<string> shared) =>
        entity.FindOwnership() is { PrincipalToDependent: { } owned } ownership
            ? $"{NameOf(ownership.PrincipalEntityType, shared)}.{owned.Name}"
            : Clean(shared.Contains(ShortName(entity)) ? entity.Name : ShortName(entity));

    // What the census can write: letters, digits, "_" and ".".
    private static string Clean(string name) => Regex.Replace(name, @"[^\w.]+", "_");

    private static string ShortName(IEntityType entity) => entity.HasSharedClrType ? entity.Name : entity.ClrType.Name;

    private static IEnumerable<string> Fields(ITypeBase type, string name) =>
        type.GetDeclaredProperties()
            .Where(p => !IsKeyToOwner(type, p))
            .Select(p => $"{name}.{Clean(p.Name)}")
            .Concat(type.GetDeclaredComplexProperties().SelectMany(c => Fields(c.ComplexType, $"{name}.{c.Name}")));

    // The link to the owner, and the number Entity Framework adds to tell the items of a collection apart.
    private static bool IsKeyToOwner(ITypeBase type, IProperty property) =>
        type is IEntityType entity && entity.FindOwnership() is { } ownership && property.IsShadowProperty()
        && (ownership.Properties.Contains(property) || property.IsPrimaryKey() && property.ClrType == typeof(int));

    private static HashSet<string> Listed()
    {
        var folder = new DirectoryInfo(AppContext.BaseDirectory);
        while (folder is not null && !File.Exists(Path.Combine(folder.FullName, Census)))
        {
            folder = folder.Parent;
        }

        Assert.True(folder is not null, $"census: {Census} not found");
        var front = File.ReadAllText(Path.Combine(folder!.FullName, Census)).Split("\n---")[0];
        return Regex.Matches(front, @"^\s*- (?:\{\s*field:\s*)?""?([\w.$]+)""?\s*(?:[,}#].*)?\r?$", RegexOptions.Multiline)
            .Select(m => m.Groups[1].Value).ToHashSet();
    }
}
