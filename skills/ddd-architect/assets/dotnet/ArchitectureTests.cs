using NetArchTest.Rules;
using Xunit;

namespace Architecture.Tests;

/// Guards the module and layering rules (DDD-T2, DDD-T5). Replace the assembly markers and module
/// namespaces with the project's own.
public class ArchitectureTests
{
    // One marker type per module assembly, e.g. typeof(Ticketing.Module).
    private static readonly System.Reflection.Assembly[] Modules = [];
    private static readonly string[] ModuleNamespaces = [];

    [Fact]
    public void Modules_do_not_reference_each_others_internals()
    {
        foreach (var module in Modules)
        {
            var others = ModuleNamespaces
                .Where(ns => !module.GetName().Name!.StartsWith(ns))
                .Where(ns => !ns.EndsWith(".Contracts"))
                .ToArray();
            var result = Types.InAssembly(module).ShouldNot().HaveDependencyOnAny(others).GetResult();
            Assert.True(result.IsSuccessful, string.Join(", ", result.FailingTypeNames ?? []));
        }
    }

    [Fact]
    public void Domain_does_not_depend_on_infrastructure()
    {
        foreach (var module in Modules)
        {
            var result = Types.InAssembly(module).That().ResideInNamespaceEndingWith(".Domain")
                .ShouldNot().HaveDependencyOnAny("Microsoft.EntityFrameworkCore", "Microsoft.AspNetCore")
                .GetResult();
            Assert.True(result.IsSuccessful, string.Join(", ", result.FailingTypeNames ?? []));
        }
    }

    [Fact]
    public void Aggregate_roots_do_not_hold_other_roots()
    {
        foreach (var root in Modules.SelectMany(m => m.GetTypes()).Where(IsAggregateRoot))
        {
            var navigations = root.GetProperties().Where(p => IsAggregateRoot(p.PropertyType)).ToList();
            Assert.True(navigations.Count == 0,
                $"{root.Name} holds {string.Join(", ", navigations.Select(p => p.Name))}: reference by id instead");
        }
    }

    private static bool IsAggregateRoot(Type t)
    {
        for (var b = t.BaseType; b is not null; b = b.BaseType)
            if (b.IsGenericType && b.GetGenericTypeDefinition().Name.StartsWith("AggregateRoot")) return true;
        return false;
    }
}
