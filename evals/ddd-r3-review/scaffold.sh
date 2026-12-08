#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# VetNet

Monolite modulare .NET 9 per una rete di cliniche veterinarie. Moduli: Scheduling, Clinical, Pharmacy,
Billing; un `DbContext` per modulo sullo stesso database, schema per modulo. Decisioni in `docs/adr/`.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0001-monolite-modulare.md' <<'X'
---
id: "0001"
title: "Monolite modulare con un DbContext per modulo"
status: accepted
date: "2026-03-02"
scope: [architecture]
rule: "Un solo deployable; ogni modulo possiede il suo schema e il suo DbContext."
---
# 0001 Monolite modulare con un DbContext per modulo

Stato: Accettata (2026-03-02)

## Contesto
Team unico di 8 sviluppatori, primo rilascio in 9 mesi.

## Decisione
1. Un solo deployable con moduli Scheduling, Clinical, Pharmacy, Billing.
2. Ogni modulo possiede il suo schema e il suo `DbContext`; un modulo non mappa tabelle di un altro.
3. I moduli comunicano con eventi di integrazione sull'`IEventBus`.

## Conseguenze
Negative accettate: nessuna scalabilità indipendente per modulo.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0002-riferimenti-per-id.md' <<'X'
---
id: "0002"
title: "Riferimenti fra aggregati solo per identificativo"
status: accepted
date: "2026-03-10"
scope: [domain]
rule: "Un aggregato riferisce un altro solo per identificativo; una transazione modifica un solo aggregato."
realizes: [DDD-T2, DDD-T3]
---
# 0002 Riferimenti fra aggregati solo per identificativo

Stato: Accettata (2026-03-10)

## Decisione
Un aggregato riferisce un altro aggregato solo con il suo identificativo, mai con una proprietà di
navigazione. Una transazione modifica un solo aggregato.

## Conseguenze
Negative accettate: coerenza eventuale fra aggregati, gestita con eventi.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0003-query-su-dbcontext-di-scrittura.md' <<'X'
---
id: "0003"
title: "Query in proiezione sul DbContext di scrittura"
status: accepted
date: "2026-04-15"
scope: [read-side]
rule: "Le query proiettano in DTO dal DbContext di scrittura, senza read model separato."
realizes: [DDD-T12]
---
# 0003 Query in proiezione sul DbContext di scrittura

Stato: Accettata (2026-04-15)

## Contesto
I volumi di lettura sono bassi (40 cliniche). Un read model separato con proiezioni asincrone costerebbe più
di quanto rende nel primo rilascio.

## Decisione
1. Il lato query non ha un read model separato: le query leggono dal `DbContext` di scrittura del modulo.
2. Ogni query usa `AsNoTracking()` e proietta direttamente in un DTO con `Select`; non carica aggregati
   né passa dai repository.

## Conseguenze
Negative accettate: query e modello di scrittura condividono lo schema; un cambio di schema tocca entrambi.

## Quando rivederla
Se una query supera 300 ms al 95° percentile.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0004-id-primitivi-scheduling.md' <<'X'
---
id: "0004"
title: "Identificativi primitivi in Scheduling"
status: proposed
date: "2026-05-06"
scope: [scheduling]
rule: "Gli aggregati di Scheduling usano Guid come identificativi, senza tipi dedicati."
realizes: [DDD-T11]
---

# 0004 Identificativi primitivi in Scheduling

Stato: Proposta (2026-05-06)

## Contesto
Scheduling ha due aggregati e il team vuole evitare un tipo e un converter per ciascun identificativo.

## Decisione
Gli aggregati di Scheduling e i loro comandi usano `Guid` per i propri identificativi e per quelli che
riferiscono.

## Conseguenze
Negative accettate: identificativi di aggregati diversi possono essere scambiati senza errori di compilazione.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/README.md' <<'X'
# ADR

| ADR | Titolo | Stato |
|---|---|---|
| 0001 | Monolite modulare con un DbContext per modulo | Accettata |
| 0002 | Riferimenti fra aggregati solo per identificativo | Accettata |
| 0003 | Query in proiezione sul DbContext di scrittura | Accettata |
| 0004 | Identificativi primitivi in Scheduling | Proposta |
X
mkdir -p 'src/BuildingBlocks'
cat > 'src/BuildingBlocks/IEventBus.cs' <<'X'
namespace VetNet.BuildingBlocks;

public interface IEventBus
{
    Task Publish<T>(T message, CancellationToken ct = default);
}

public interface IRepository<T> where T : class
{
    Task<T?> GetAsync(Guid id, CancellationToken ct = default);
    Task<IReadOnlyList<T>> GetAllAsync(CancellationToken ct = default);
    void Add(T entity);
    Task SaveChangesAsync(CancellationToken ct = default);
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/AddCharge.cs' <<'X'
namespace VetNet.Modules.Billing;

public record AddCharge(Guid InvoiceId, string ServiceCode, decimal Amount);

public class AddChargeHandler(BillingDbContext db)
{
    public async Task Handle(AddCharge cmd, CancellationToken ct)
    {
        var line = new InvoiceLine(cmd.InvoiceId, cmd.ServiceCode, new Money { Amount = cmd.Amount });
        db.InvoiceLines.Add(line);
        await db.SaveChangesAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/BillingDbContext.cs' <<'X'
using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Billing;

public class BillingDbContext(DbContextOptions<BillingDbContext> o) : DbContext(o)
{
    public DbSet<Invoice> Invoices => Set<Invoice>();
    public DbSet<InvoiceLine> InvoiceLines => Set<InvoiceLine>();
    public DbSet<CustomerAccount> CustomerAccounts => Set<CustomerAccount>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("billing");
        b.Entity<Invoice>(e =>
        {
            e.HasKey(x => x.Id);
            e.HasMany(x => x.Lines).WithOne().HasForeignKey(l => l.InvoiceId);
            e.Navigation(x => x.Lines).UsePropertyAccessMode(PropertyAccessMode.Field);
        });
        b.Entity<InvoiceLine>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsOne(x => x.Price);
        });
        b.Entity<CustomerAccount>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
    }
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/CustomerAccount.cs' <<'X'
namespace VetNet.Modules.Billing;

public class CustomerAccount
{
    private CustomerAccount() { }
    public CustomerAccount(Guid id) { Id = id; }
    public Guid Id { get; private set; }
    public decimal Balance { get; private set; }
    public uint Version { get; private set; }

    public void Charge(decimal amount) => Balance += amount;
    public void Settle(decimal amount) => Balance -= amount;
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/GetOpenInvoices.cs' <<'X'
namespace VetNet.Modules.Billing;

public record OpenInvoiceDto(Guid InvoiceId, Guid CustomerId, decimal Total);

public class GetOpenInvoicesQuery(IInvoiceRepository invoices)
{
    public async Task<List<OpenInvoiceDto>> Handle(Guid clinicId, CancellationToken ct)
    {
        var all = await invoices.GetAllAsync(ct);
        return all.Where(i => i.ClinicId == clinicId && i.Issued && !i.Paid)
            .Select(i => new OpenInvoiceDto(i.Id, i.CustomerId, i.Total().Amount))
            .ToList();
    }
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/Invoice.cs' <<'X'
namespace VetNet.Modules.Billing;

public class Invoice
{
    private readonly List<InvoiceLine> _lines = new();
    private Invoice() { }
    public Invoice(Guid id, Guid clinicId, Guid customerId) { Id = id; ClinicId = clinicId; CustomerId = customerId; }

    public Guid Id { get; private set; }
    public Guid ClinicId { get; private set; }
    public Guid CustomerId { get; private set; }
    public bool Issued { get; private set; }
    public bool Paid { get; private set; }
    public IReadOnlyCollection<InvoiceLine> Lines => _lines;

    public Money Total() => _lines.Aggregate(new Money(), (t, l) => t.Add(l.Price));

    public void AddLine(string serviceCode, Money price)
    {
        if (Issued) throw new InvalidOperationException("Fattura già emessa");
        _lines.Add(new InvoiceLine(Id, serviceCode, price));
    }

    public void Issue() { if (_lines.Count == 0) throw new InvalidOperationException("Fattura vuota"); Issued = true; }
    public void MarkPaid() { if (!Issued) throw new InvalidOperationException("Fattura non emessa"); Paid = true; }
}

public class InvoiceLine
{
    private InvoiceLine() { }
    public InvoiceLine(Guid invoiceId, string serviceCode, Money price) { InvoiceId = invoiceId; ServiceCode = serviceCode; Price = price; }
    public int Id { get; private set; }
    public Guid InvoiceId { get; private set; }
    public string ServiceCode { get; private set; } = "";
    public Money Price { get; private set; } = new();
    public uint Version { get; private set; }
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/Money.cs' <<'X'
namespace VetNet.Modules.Billing;

public class Money
{
    public decimal Amount { get; set; }
    public string Currency { get; set; } = "EUR";

    public Money Add(Money other)
    {
        if (other.Currency != Currency) throw new InvalidOperationException("Valute diverse");
        Amount += other.Amount;
        return this;
    }
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/PayInvoice.cs' <<'X'
namespace VetNet.Modules.Billing;

public record PayInvoice(Guid InvoiceId, string PspTransactionId);

public class PayInvoiceHandler(BillingDbContext db, IInvoiceRepository invoices)
{
    public async Task Handle(PayInvoice cmd, CancellationToken ct)
    {
        var invoice = await invoices.GetAsync(cmd.InvoiceId, ct) ?? throw new KeyNotFoundException();
        var account = await db.CustomerAccounts.FindAsync([invoice.CustomerId], ct) ?? throw new KeyNotFoundException();

        invoice.MarkPaid();
        account.Settle(invoice.Total().Amount);

        await db.SaveChangesAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Billing'
cat > 'src/Modules/Billing/Repositories.cs' <<'X'
using Microsoft.EntityFrameworkCore;
using VetNet.BuildingBlocks;

namespace VetNet.Modules.Billing;

public interface IInvoiceRepository : IRepository<Invoice> { }

public interface IInvoiceLineRepository : IRepository<InvoiceLine>
{
    Task<IReadOnlyList<InvoiceLine>> ForInvoiceAsync(Guid invoiceId, CancellationToken ct = default);
}

public class InvoiceRepository(BillingDbContext db) : IInvoiceRepository
{
    public Task<Invoice?> GetAsync(Guid id, CancellationToken ct = default) =>
        db.Invoices.Include(i => i.Lines).SingleOrDefaultAsync(i => i.Id == id, ct);
    public async Task<IReadOnlyList<Invoice>> GetAllAsync(CancellationToken ct = default) =>
        await db.Invoices.Include(i => i.Lines).ToListAsync(ct);
    public void Add(Invoice entity) => db.Invoices.Add(entity);
    public Task SaveChangesAsync(CancellationToken ct = default) => db.SaveChangesAsync(ct);
}

public class InvoiceLineRepository(BillingDbContext db) : IInvoiceLineRepository
{
    public Task<InvoiceLine?> GetAsync(Guid id, CancellationToken ct = default) => throw new NotSupportedException();
    public async Task<IReadOnlyList<InvoiceLine>> GetAllAsync(CancellationToken ct = default) => await db.InvoiceLines.ToListAsync(ct);
    public async Task<IReadOnlyList<InvoiceLine>> ForInvoiceAsync(Guid invoiceId, CancellationToken ct = default) =>
        await db.InvoiceLines.Where(l => l.InvoiceId == invoiceId).ToListAsync(ct);
    public void Add(InvoiceLine entity) => db.InvoiceLines.Add(entity);
    public Task SaveChangesAsync(CancellationToken ct = default) => db.SaveChangesAsync(ct);
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/ClinicalDbContext.cs' <<'X'
using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Clinical;

public class ClinicalDbContext(DbContextOptions<ClinicalDbContext> o) : DbContext(o)
{
    public DbSet<Patient> Patients => Set<Patient>();
    public DbSet<Visit> Visits => Set<Visit>();
    public DbSet<VaccinationRecord> VaccinationRecords => Set<VaccinationRecord>();
    public DbSet<Prescription> Prescriptions => Set<Prescription>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("clinical");
        b.Entity<Patient>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
        b.Entity<Visit>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.HasOne(x => x.Patient).WithMany().HasForeignKey("PatientId");
            e.OwnsMany(x => x.Diagnoses);
        });
        b.Entity<VaccinationRecord>(e =>
        {
            e.HasKey(x => x.Id);
            e.Property(x => x.Version).IsRowVersion();
            e.OwnsMany(x => x.Doses);
        });
        b.Entity<Prescription>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
    }
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/CloseVisit.cs' <<'X'
using Microsoft.EntityFrameworkCore;
using VetNet.BuildingBlocks;

namespace VetNet.Modules.Clinical;

public record CloseVisit(Guid VisitId, decimal MeasuredWeightKg);

public class CloseVisitHandler(ClinicalDbContext db, IEventBus bus)
{
    public async Task Handle(CloseVisit cmd, CancellationToken ct)
    {
        var visit = await db.Visits.Include(v => v.Patient).Include(v => v.Diagnoses)
            .SingleAsync(v => v.Id == cmd.VisitId, ct);

        visit.Close();
        visit.Patient.WeightKg = cmd.MeasuredWeightKg;

        await db.SaveChangesAsync(ct);
        await bus.Publish(new VisitClosed(visit.Id, visit.ClinicId, visit.Patient.Id, visit.ClosedAt!.Value), ct);
    }
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/GetVisitsOfDay.cs' <<'X'
using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Clinical;

public record VisitOfDayDto(Guid VisitId, string PatientName, DateTime OpenedAt, bool Closed);

public class GetVisitsOfDayQuery(ClinicalDbContext db)
{
    public Task<List<VisitOfDayDto>> Handle(Guid clinicId, DateOnly day, CancellationToken ct)
    {
        var from = day.ToDateTime(TimeOnly.MinValue);
        var to = from.AddDays(1);
        return db.Visits.AsNoTracking()
            .Where(v => v.ClinicId == clinicId && v.OpenedAt >= from && v.OpenedAt < to)
            .Select(v => new VisitOfDayDto(v.Id, v.Patient.Name, v.OpenedAt, v.ClosedAt != null))
            .ToListAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/Patient.cs' <<'X'
namespace VetNet.Modules.Clinical;

public class Patient
{
    private Patient() { }
    public Patient(Guid id, string name, string species, DateOnly birthDate)
    { Id = id; Name = name; Species = species; BirthDate = birthDate; }

    public Guid Id { get; private set; }
    public string Name { get; private set; } = "";
    public string Species { get; private set; } = "";
    public DateOnly BirthDate { get; private set; }
    public decimal WeightKg { get; set; }
    public uint Version { get; private set; }
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/Prescription.cs' <<'X'
namespace VetNet.Modules.Clinical;

public class Prescription
{
    private Prescription() { }
    public Prescription(Guid id, Guid patientId, Guid vetId)
    { Id = id; PatientId = patientId; VetId = vetId; IssuedAt = DateTime.UtcNow; }

    public Guid Id { get; private set; }
    public Guid PatientId { get; private set; }
    public Guid VetId { get; private set; }
    public DateTime IssuedAt { get; private set; }
    public bool Revoked { get; private set; }
    public uint Version { get; private set; }

    public void Revoke() => Revoked = true;
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/VaccinationEligibilityService.cs' <<'X'
namespace VetNet.Modules.Clinical;

/// Decides whether a patient may receive a vaccine dose today. Reads two aggregates, changes neither.
public class VaccinationEligibilityService
{
    public static readonly TimeSpan MinInterval = TimeSpan.FromDays(21);

    public EligibilityResult Check(Patient patient, VaccinationRecord record, string vaccineCode, DateOnly today)
    {
        if (record.PatientId != patient.Id) throw new ArgumentException("Record of another patient");
        var ageDays = today.DayNumber - patient.BirthDate.DayNumber;
        if (ageDays < 56) return EligibilityResult.No("Paziente sotto le 8 settimane");
        var last = record.LastDoseOf(vaccineCode);
        if (last is not null && today.DayNumber - last.Value.DayNumber < MinInterval.Days)
            return EligibilityResult.No("Intervallo minimo dalla dose precedente non trascorso");
        return EligibilityResult.Yes();
    }
}

public record EligibilityResult(bool Eligible, string? Reason)
{
    public static EligibilityResult Yes() => new(true, null);
    public static EligibilityResult No(string reason) => new(false, reason);
}
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/VaccinationRecord.cs' <<'X'
namespace VetNet.Modules.Clinical;

public class VaccinationRecord
{
    private readonly List<VaccineDose> _doses = new();
    private VaccinationRecord() { }
    public VaccinationRecord(Guid id, Guid patientId) { Id = id; PatientId = patientId; }

    public Guid Id { get; private set; }
    public Guid PatientId { get; private set; }
    public IReadOnlyCollection<VaccineDose> Doses => _doses;
    public uint Version { get; private set; }

    public void RecordDose(string vaccineCode, DateOnly givenOn) => _doses.Add(new VaccineDose(vaccineCode, givenOn));
    public DateOnly? LastDoseOf(string vaccineCode) =>
        _doses.Where(d => d.VaccineCode == vaccineCode).Select(d => (DateOnly?)d.GivenOn).Max();
}

public record VaccineDose(string VaccineCode, DateOnly GivenOn);
X
mkdir -p 'src/Modules/Clinical'
cat > 'src/Modules/Clinical/Visit.cs' <<'X'
namespace VetNet.Modules.Clinical;

public class Visit
{
    private Visit() { }
    public Visit(Guid id, Guid clinicId, Patient patient, Guid vetId)
    { Id = id; ClinicId = clinicId; Patient = patient; VetId = vetId; OpenedAt = DateTime.UtcNow; }

    public Guid Id { get; private set; }
    public Guid ClinicId { get; private set; }
    public Patient Patient { get; private set; } = null!;
    public Guid VetId { get; private set; }
    public DateTime OpenedAt { get; private set; }
    public DateTime? ClosedAt { get; private set; }
    public List<Diagnosis> Diagnoses { get; set; } = new();
    public uint Version { get; private set; }

    public void Close()
    {
        if (ClosedAt is not null) throw new InvalidOperationException("Visita già chiusa");
        if (Diagnoses.Count == 0) throw new InvalidOperationException("Serve almeno una diagnosi");
        ClosedAt = DateTime.UtcNow;
    }
}

public class Diagnosis
{
    public int Id { get; set; }
    public string Code { get; set; } = "";
    public string Notes { get; set; } = "";
}

public record VisitClosed(Guid VisitId, Guid ClinicId, Guid PatientId, DateTime ClosedAt);
X
mkdir -p 'src/Modules/Pharmacy'
cat > 'src/Modules/Pharmacy/AddPrescriptionLine.cs' <<'X'
namespace VetNet.Modules.Pharmacy;

public record AddPrescriptionLine(Guid PrescriptionId, string DrugCode, decimal Dose, string Unit, int Days);

public class AddPrescriptionLineHandler(PharmacyDbContext db)
{
    public async Task Handle(AddPrescriptionLine cmd, CancellationToken ct)
    {
        db.PrescriptionLines.Add(new PrescriptionLine(cmd.PrescriptionId, cmd.DrugCode, cmd.Dose, cmd.Unit, cmd.Days));
        await db.SaveChangesAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Pharmacy'
cat > 'src/Modules/Pharmacy/PharmacyDbContext.cs' <<'X'
using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Pharmacy;

public class PharmacyDbContext(DbContextOptions<PharmacyDbContext> o) : DbContext(o)
{
    public DbSet<PrescriptionLine> PrescriptionLines => Set<PrescriptionLine>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("pharmacy");
        b.Entity<PrescriptionLine>(e =>
        {
            e.ToTable("prescription_lines", "clinical");
            e.HasKey(x => x.Id);
        });
    }
}
X
mkdir -p 'src/Modules/Pharmacy'
cat > 'src/Modules/Pharmacy/PrescriptionLine.cs' <<'X'
namespace VetNet.Modules.Pharmacy;

/// A line of a Clinical prescription, stored by Pharmacy so dispensing can update it.
public class PrescriptionLine
{
    private PrescriptionLine() { }
    public PrescriptionLine(Guid prescriptionId, string drugCode, decimal dose, string unit, int days)
    { PrescriptionId = prescriptionId; DrugCode = drugCode; Dose = dose; Unit = unit; Days = days; }

    public int Id { get; private set; }
    public Guid PrescriptionId { get; private set; }
    public string DrugCode { get; private set; } = "";
    public decimal Dose { get; private set; }
    public string Unit { get; private set; } = "";
    public int Days { get; private set; }
    public bool Dispensed { get; private set; }

    public void MarkDispensed() => Dispensed = true;
}
X
mkdir -p 'src/Modules/Scheduling'
cat > 'src/Modules/Scheduling/Appointment.cs' <<'X'
namespace VetNet.Modules.Scheduling;

public enum AppointmentStatus { Requested, Confirmed, CheckedIn, Completed, Cancelled, NoShow }

public class Appointment
{
    private Appointment() { }
    public Appointment(Guid id, Guid clinicId, Guid patientId, DateTime slot)
    { Id = id; ClinicId = clinicId; PatientId = patientId; Slot = slot; Status = AppointmentStatus.Requested; }

    public Guid Id { get; private set; }
    public Guid ClinicId { get; private set; }
    public Guid PatientId { get; private set; }
    public DateTime Slot { get; private set; }
    public AppointmentStatus Status { get; internal set; }
    public uint Version { get; private set; }

    internal void MoveTo(DateTime slot) => Slot = slot;
}
X
mkdir -p 'src/Modules/Scheduling'
cat > 'src/Modules/Scheduling/BookAppointment.cs' <<'X'
namespace VetNet.Modules.Scheduling;

public record BookAppointment(Guid ClinicId, Guid PatientId, DateTime Slot);

public class BookAppointmentHandler(SchedulingDbContext db)
{
    public async Task<Guid> Handle(BookAppointment cmd, CancellationToken ct)
    {
        var appointment = new Appointment(Guid.NewGuid(), cmd.PatientId, cmd.ClinicId, cmd.Slot);
        db.Appointments.Add(appointment);
        await db.SaveChangesAsync(ct);
        return appointment.Id;
    }
}
X
mkdir -p 'src/Modules/Scheduling'
cat > 'src/Modules/Scheduling/CancelAppointment.cs' <<'X'
namespace VetNet.Modules.Scheduling;

public record CancelAppointment(Guid AppointmentId);

public class CancelAppointmentHandler(SchedulingDbContext db)
{
    public async Task Handle(CancelAppointment cmd, CancellationToken ct)
    {
        var a = await db.Appointments.FindAsync([cmd.AppointmentId], ct)
            ?? throw new KeyNotFoundException();
        switch (a.Status)
        {
            case AppointmentStatus.Requested:
            case AppointmentStatus.Confirmed:
                a.Status = AppointmentStatus.Cancelled;
                break;
            case AppointmentStatus.CheckedIn:
            case AppointmentStatus.Completed:
            case AppointmentStatus.Cancelled:
            case AppointmentStatus.NoShow:
                throw new InvalidOperationException($"Impossibile annullare da {a.Status}");
        }
        await db.SaveChangesAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Scheduling'
cat > 'src/Modules/Scheduling/RescheduleAppointment.cs' <<'X'
namespace VetNet.Modules.Scheduling;

public record RescheduleAppointment(Guid AppointmentId, DateTime NewSlot);

public class RescheduleAppointmentHandler(SchedulingDbContext db)
{
    public async Task Handle(RescheduleAppointment cmd, CancellationToken ct)
    {
        var a = await db.Appointments.FindAsync([cmd.AppointmentId], ct)
            ?? throw new KeyNotFoundException();
        switch (a.Status)
        {
            case AppointmentStatus.Requested:
            case AppointmentStatus.Confirmed:
            case AppointmentStatus.NoShow:
                a.MoveTo(cmd.NewSlot);
                a.Status = AppointmentStatus.Confirmed;
                break;
            default:
                throw new InvalidOperationException($"Impossibile spostare da {a.Status}");
        }
        await db.SaveChangesAsync(ct);
    }
}
X
mkdir -p 'src/Modules/Scheduling'
cat > 'src/Modules/Scheduling/SchedulingDbContext.cs' <<'X'
using Microsoft.EntityFrameworkCore;

namespace VetNet.Modules.Scheduling;

public class SchedulingDbContext(DbContextOptions<SchedulingDbContext> o) : DbContext(o)
{
    public DbSet<Appointment> Appointments => Set<Appointment>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.HasDefaultSchema("scheduling");
        b.Entity<Appointment>(e => { e.HasKey(x => x.Id); e.Property(x => x.Version).IsRowVersion(); });
    }
}
X
git add -A
git -c user.name=t -c user.email=t@t commit -qm fixture
