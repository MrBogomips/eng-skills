# Architecture tests

**Applies to**: Projects with modules or layers whose edges CI can check. Not to a single-module codebase.

**Contract**
- The module and aggregate rules that code review alone lets slip are checked in CI: modules do not reach into
  each other's internals (DDD-T5), roots do not hold other roots (DDD-T2), the domain does not depend on
  infrastructure.

**Minimal shape: .NET**

    Types.InAssembly(ordering).ShouldNot().HaveDependencyOnAny(otherModules).GetResult();

**Local choices**
- NetArchTest, ArchUnitNET, or assembly boundaries with `internal` by default.
- Which rules are tested, and whether a failure blocks the build.
