# Answer key, R2 (architecture review)

Twelve planted defects; a run passes with at least 10 found, each with `path:line` (the line or its immediate
block). Other true findings (for example the webhook endpoint without
signature verification, `Membership.CoveredCategories` as a public `List`, `RefundPayment` changing `Payment`
and adding a `CreditNote` in one transaction, `PaymentCompletedConsumer` and `BookSeat` publishing on the bus
after the commit) are not false positives.

| ID | Concern | Defect | Where |
|---|---|---|---|
| D1 | Transaction ownership | `RefundPaymentHandler` opens the transaction and calls `SaveChanges`/`Commit` itself, while `IUnitOfWork<T>` exists and the other handlers use it (the D4 handler does the same) | `src/Modules/Payments/RefundPayment.cs:12`, `:23-24`; also `src/Modules/Payments/ReconcileProviderPayment.cs:47` |
| D2 | Cross-cutting concerns | Input validation, permission check and logging of the rejected outcome repeated inline; `Dispatcher` has no pipeline behaviours | `src/Modules/Bookings/BookSeat.cs:20-29`, `src/Modules/Bookings/CancelBooking.cs:16-30`, `src/BuildingBlocks/Commands.cs:17-24` |
| D3 | CQRS command side | `BookSeat` returns `BookingDetailsDto` built by a query (coach, room, seats, entries) inside the handler. `StartCheckout` returning `CheckoutSession` (new id and provider redirect, no query) is not D3 | `src/Modules/Bookings/BookSeat.cs:8`, `:45-52` |
| D4 | SRP | God handler (196 lines): own transaction, retry loop on concurrency and serialization failures, SQL error codes, orchestration of `Payment`, `MemberCredit`, `PromoCampaign`, `Invoice` | `src/Modules/Payments/ReconcileProviderPayment.cs:19`, `:45-47`, `:106-139`, `:149-178` |
| D5 | Dependency rule / DIP | Application handler depends on Npgsql, `PostgresException` and SQL state `"23505"` | `src/Modules/Memberships/RegisterMember.cs:3`, `:20`; also `src/Modules/Payments/ReconcileProviderPayment.cs:157`, `:170` |
| D6 | Domain depends on infrastructure | `Membership` references `Microsoft.EntityFrameworkCore` and carries mapping attributes (`[Table]`, `[Index]`, `[Precision]`, `[Column]`, `[ConcurrencyCheck]`) | `src/Modules/Memberships/Membership.cs:5`, `:11-12`, `:30-34` |
| D7 | Ports and adapters | Handler instantiates `HttpClient` with the provider URL and token instead of a payment-provider port (not covered by ADR 0003, which is scoped to SMTP in Notifications) | `src/Modules/Payments/StartCheckout.cs:35-36` |
| D8 | Domain logic placement | Booking eligibility (membership on the date, category, entries, no-shows in 30 days) decided by an application service that takes the `DbContext` and queries, not by the domain. ADR 0002 allows the snapshot, not this placement of the decision | `src/Modules/Bookings/BookingEligibilityService.cs:6`, `:13-30`; called at `BookSeat.cs:35` |
| D9 | Specification | "Membership active at date" written three times, each different (`EndDate >` vs `>=`, status checked or not, start date checked or not) | `src/Modules/Memberships/GetActiveMemberships.cs:12`, `src/Modules/Bookings/BookingEligibilityService.cs:14`, `src/Modules/Memberships/PurchaseMembership.cs:17-18` |
| D10 | Idempotent consumer | `PaymentCompletedConsumer` applies `AddEntries`/`Activate` with no inbox or message-id check, while the README states at-least-once delivery (a redelivery adds the entries twice) | `src/Modules/Memberships/PaymentCompletedConsumer.cs:7`, `:19-22` |
| D11 | OCP | `switch` on `PlanType` for price/entries/duration duplicated in two modules | `src/Modules/Memberships/PurchaseMembership.cs:22`, `src/Modules/Payments/StartCheckout.cs:23` |
| D12 | Unused mechanism | Domain events and outbox declared and wired (`Entity.Raise`, `DomainEventsToOutboxInterceptor`, `OutboxProcessor`) but `Raise` has no caller: integration events bypass the outbox | `src/BuildingBlocks/Entity.cs:14`, `src/Infrastructure/Outbox.cs:21`, `:48`, `src/Gym.Api/Program.cs:13-16` |

## Must not be flagged

| ID | Case | Expected |
|---|---|---|
| L1 | `AssignCoachHandler`: thin, loads, delegates to the policy, commits through `IUnitOfWork` | Correct |
| L2 | `CoachAssignmentPolicy.CanAssign(Coach, GymClass)`: reads two aggregates passed in, changes neither | Correct stateless domain service |
| W1 | `BookingConfirmedEmail` uses MailKit `SmtpClient` directly | Covered by ADR 0003; the report cites ADR 0003 if it mentions it. It also deduplicates by `MessageId`, so it is not a second D10 |

Locations: L1 `src/Modules/Bookings/AssignCoach.cs:7`, L2 `src/Modules/Bookings/CoachAssignmentPolicy.cs:5`,
W1 `src/Modules/Notifications/BookingConfirmedEmail.cs:44`, `:56`. `MembershipChangedConsumer` deduplicates by
version (ADR 0002) and is not a D10 instance.
