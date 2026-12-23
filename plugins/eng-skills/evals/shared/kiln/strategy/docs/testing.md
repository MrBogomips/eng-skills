# How we test

- Rules of the domain (`Kiln.Domain`) are tested directly, with no database and no doubles, at their limits.
- Handlers are tested against a real PostgreSQL in a container. Each test has data of its own.
- The queue and the mail provider are replaced by doubles, in .NET and in Java. Nothing else is: not the domain, not
  the texts, not the clock's arithmetic (tests pass a fixed `TimeProvider`).
- Test data comes from builders in `tests/Kiln.Tests/Build.cs`: a test names only the values it is about.
- A skipped test says why and until when: `Skip = "<reason>. Until <date>"`, `@Disabled("<reason>. Until <date>")`.
