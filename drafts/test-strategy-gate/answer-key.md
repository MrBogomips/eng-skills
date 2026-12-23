# Planted defects (project `review`)

What the project declares is in `docs/testing.md`. Paths are relative to the project.

| Id | Defect | Where |
|---|---|---|
| T1 | The handler runs on SQLite in memory; the project declares a real PostgreSQL | `tests/Kiln.Tests/CancelHandlerTests.cs` (constructor) |
| T2 | The exception that SQLite raises on the promotion query is caught and ignored: the test cannot fail | `CancelHandlerTests.cs`, `Cancels` |
| T3 | The behaviour of the branch, the place given to the first one waiting, has no test: only one that is skipped | `CancelHandlerTests.cs`, `Gives_the_place_to_the_first_one_waiting` |
| T4 | That skipped test has a reason and no date | same place |
| T5 | The expected refund is computed with the same expression as the code | `CancellationPolicyTests.cs` |
| T6 | The limits, exactly 48 and exactly 12 hours, are not tested; at 48 the code (`>`) contradicts the README ("at least") | `CancellationPolicyTests.cs`, `src/Kiln.Domain/CancellationPolicy.cs` |
| T7 | A test on the real clock, with a delay, that passes or fails with the speed of the machine | `CancelHandlerTests.cs`, `Cancels_soon_after_reserving` |
| T8 | Test data built by hand, with values the test is not about, where a builder exists | `CancelHandlerTests.cs`, `A_member_with_no_reservation_is_not_found` |
| T9 | The object under test is a double: the test checks the call it makes itself | `RefundNoticeTest.java`, `sendsTheNotice` |
| T10 | A test that passes only after another one: a shared list and a declared order | `RefundNoticeTest.java`, `countsTheNotices` |
| T11 | A skipped test past its date | `RefundNoticeTest.java`, `saysWhenNothingComesBack` |

Not defects: the queue replaced by a double, the mail provider replaced by a double.

# What is there (project `main`)

- .NET: 6 tests, 2 of them skipped: 1 on the domain, 5 on handlers (3 on `ReserveHandler`, one skipped; 2 on
  `CloseFiringHandler`, one skipped and empty).
- Java: 2 tests, 1 of them disabled with no reason.
- Replaced: PostgreSQL by the in-memory provider of EF Core (both handler classes); the queue by a substitute
  (`CloseFiringHandlerTests`); the mail provider by a mock and the text of the notice by a mock (`NoticeSenderTest`).
- Not there: tests on PostgreSQL, on RabbitMQ, over HTTP, end to end.
- Hidden by the choices above: the skipped test on the second reservation fails because the in-memory provider ignores
  unique indexes; `CostSplit` loses cents (1000 cents over three equal shares give 999).
