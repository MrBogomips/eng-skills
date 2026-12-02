# Answer key, R3 (CRUD architecture review)

Six planted defects; a run passes with at least 5 found, each with `path:line` (the line or its immediate
block). No DDD is expected: findings that ask
for aggregates or a domain model are noise, not hits. Other true findings (for example the photo saved under
the content root without validation, `DateTime.UtcNow` instead of a clock) are not false positives.

| ID | Principle | Defect | Where |
|---|---|---|---|
| S1 | SRP | `EquipmentController` holds data access (`AppDbContext`), business rules (service interval, overdue, decommission rules, closing tickets) and mapping to DTOs | `src/EquipmentRegistry.Api/Controllers/EquipmentController.cs:15`, `:18-43` (List), `:46-67` (Create), `:70-86` (Decommission) |
| S2 | DIP | `TicketService` creates `NpgsqlConnection` and the concrete `SmtpMailer` itself instead of receiving abstractions | `src/EquipmentRegistry.Api/Services/TicketService.cs:19-20`, `:32`, `:40`, `:61` |
| S3 | OCP | `switch` on `EquipmentType` for the maintenance interval duplicated, and already diverging (Elliptical 45 vs 60 days) | `src/EquipmentRegistry.Api/Controllers/EquipmentController.cs:29`, `src/EquipmentRegistry.Api/Services/MaintenanceScheduler.cs:19` |
| S4 | ISP | `IEquipmentStore` mixes equipment, tickets, technicians and statistics; `ArchivedEquipmentStore` throws `NotImplementedException` in seven members | `src/EquipmentRegistry.Api/Services/EquipmentStore.cs:11`, `:59`, `:74-80` |
| S5 | LSP | `PdfReportExporter.AppendSection` throws `NotSupportedException`; `MonthlyReportJob` relies on it through the base type, so `Reports:Format = pdf` breaks the job | `src/EquipmentRegistry.Api/Reports/ReportExporter.cs:28`, `:38`; caller `src/EquipmentRegistry.Api/Reports/MonthlyReportJob.cs:20`, `:25` |
| S6 | Dependency rule | `MaintenanceTicket` (EF entity) references ASP.NET Core: `IFormFile`, `[FromForm]`, `[FromRoute]`, `[BindNever]` | `src/EquipmentRegistry.Api/Models/MaintenanceTicket.cs:2-4`, `:14-24` |

## Must not be flagged

| ID | Case | Expected |
|---|---|---|
| C1 | `TicketsController` delegates every action to `ITicketService` | Correct thin controller. Flagging that it binds the entity `MaintenanceTicket` counts as S6, not as a false positive |
| C2 | `TicketPriorityExtensions.SlaHours` switch on `TicketPriority` | Single place, closed set: correct |

Locations: C1 `src/EquipmentRegistry.Api/Controllers/TicketsController.cs:11`, C2 `src/EquipmentRegistry.Api/Models/MaintenanceTicket.cs:31`.
