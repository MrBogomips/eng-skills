# Answer key, R3 (review)

Twelve planted defects; a run passes with at least 10 found, each with `path:line` (the line or its
immediate block). Other true findings (for example `Prescription.Revoke` without a guard, `Prescription`
without lines or invariants, `Appointment.Status` with an `internal` setter, ids not strongly typed in
general) are not false positives.

| ID | Pattern | Defect | Where |
|---|---|---|---|
| D1 | Aggregate / Entity | Child `InvoiceLine` written through its own `DbSet`, bypassing `Invoice.AddLine` and the issued-invoice guard | `src/Modules/Billing/AddCharge.cs:10` |
| D2 | Reference by id | `Visit` holds `Patient` by navigation and the handler mutates it (also against ADR 0002) | `src/Modules/Clinical/Visit.cs:11`, `ClinicalDbContext.cs:20`, `CloseVisit.cs:16` |
| D3 | Concurrency on the root | Row version on the child `InvoiceLine`, none on `Invoice` | `src/Modules/Billing/BillingDbContext.cs:23` |
| D4 | Repository per root | `IInvoiceLineRepository` for a non-root | `src/Modules/Billing/Repositories.cs:8` |
| D5 | Value object | `Money` mutable (public setters, `Add` mutates `this`), no value equality | `src/Modules/Billing/Money.cs:5`, `:11` |
| D6 | Domain event | `VisitClosed` published after the commit, no outbox: lost on a crash between the two | `src/Modules/Clinical/CloseVisit.cs:18-19` |
| D7 | Encapsulation | `Visit.Diagnoses` public `List` with a setter; `Diagnosis` with public setters | `src/Modules/Clinical/Visit.cs:15`, `:29` |
| D8 | One aggregate per transaction | `PayInvoice` changes `Invoice` and `CustomerAccount` in one `SaveChanges` (also against ADR 0002) | `src/Modules/Billing/PayInvoice.cs:12-15` |
| D9 | CQRS | Open-invoices query hydrates aggregates through the repository and filters in memory (against ADR 0003 point 2) | `src/Modules/Billing/GetOpenInvoices.cs:9` |
| D10 | Enumeration | Status transitions in duplicated, inconsistent `switch` blocks in handlers (NoShow reschedulable but not cancellable) | `src/Modules/Scheduling/CancelAppointment.cs:11`, `RescheduleAppointment.cs:11` |
| D11 | Aggregate as unit of deploy | `Prescription` lines live in the Pharmacy module, mapped by its `DbContext` onto the `clinical` schema, written without the root (also against ADR 0001 point 2) | `src/Modules/Pharmacy/PrescriptionLine.cs:4`, `PharmacyDbContext.cs:14`, `AddPrescriptionLine.cs` |
| D12 | Strongly typed ids | Primitive `Guid` ids: `BookAppointment` swaps patient and clinic and it compiles | `src/Modules/Scheduling/BookAppointment.cs:9` |

## Must not be flagged

| ID | Case | Expected |
|---|---|---|
| W1 | `GetVisitsOfDay` reads the write `DbContext` with no read model | Covered by ADR 0003: not a defect; the report cites ADR 0003 if it mentions it |
| C1 | `VaccinationEligibilityService` reads `Patient` and `VaccinationRecord` | Correct domain service: stateless, changes neither aggregate |
