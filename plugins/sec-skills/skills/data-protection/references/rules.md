# Data protection rule catalog

Rules of the `data-protection` skill, prefix `SEC-D`. Each rule has a stable identifier and a fixed severity: a review
or a check cites them and never changes the severity. The tailoring chooses a rule's variant; it never waives a rule.
An exception is an entry of the tailoring's `exceptions`: it names one subject and an accepted decision whose `realizes`
lists the rule.

Contents: SEC-D1 census · SEC-D2 retention enforced · SEC-D3 logs and addresses · SEC-D4 what leaves the service ·
SEC-D5 encryption · SEC-D6 trace of access · SEC-D7 only what the purpose uses.

Severity: **high** shows personal data to someone who should not see it, or keeps it past its time; **medium** lets a
later change do it unseen, or makes the damage larger when another protection fails.

The rules are technical. None of them says whether a project complies with a law.

## SEC-D1 · medium

Every stored field is in the census: a personal one with its class, purpose and retention.

- **Applies to:** every field of the data model, hidden columns, embedded types and serialized copies included; every
  destination that receives personal data.
- **Does not apply to:** data the service only passes on without storing or logging it.
- **What counts as personal:** what says something about a person who can be told apart, alone or through what it is
  linked to. Free text counts, because nobody controls what is written there. A copy of a personal field counts again.
- **Variants:** `census`, where the file is; `classes`, the project's scale; `retention`, its named times.
- **Verified by:** checks `census-values` and `census-complete`; the reviewer reads whether a field under `not_personal`
  is personal, and lists the personal fields one by one when there is no census: one finding.

## SEC-D2 · high

Every retention time is enforced by code that runs, on every copy.

- **Applies to:** every time the tailoring, a setting or a document of the project promises, and every personal field.
- **Does not apply to:** backups and stores of other services: they go to "Decisions needed".
- **What counts:** the code uses the time that was promised, something starts it, it reaches every copy (events,
  serialized records, files), and it covers the records on which the date it compares is missing. Making the data
  anonymous counts as deleting it, when nothing left can be linked back to the person. Personal data for which nobody set a
  time is one finding, with the fields it covers.
- **Variants:** `retention`, with the code in `enforced_by` and its test in `tested_by`.
- **Verified by:** check `retention-enforced` (the code and the test are named and exist); the reviewer reads what
  they do.

## SEC-D3 · high

No personal data in logs, traces, metrics, addresses or error messages.

- **Applies to:** every log call, also through an object that prints its own fields; paths and query strings, which
  servers and proxies log; the text of errors that reaches a caller or a log.
- **Does not apply to:** an internal identifier that means nothing outside the service; the access trace of SEC-D6.
- **Variants:** none.
- **Verified by:** the reviewer: what each log call prints, following `toString`, records and structured arguments.

## SEC-D4 · high

What leaves the service holds only the fields its receiver needs.

- **Applies to:** calls to other services, replies of the operations, exports, messages and events other services read.
- **Does not apply to:** who may call an operation: that is SEC-A1 of the `access-control` skill.
- **What counts:** the payload is a type of its own that names its fields. A stored entity sent whole is a finding even when
  every field is needed today, because the next field added to it leaves too.
- **Variants:** `destinations` in the census says which fields each receiver gets.
- **Verified by:** the reviewer: each place that sends or returns an object, against what the receiver does with it.

## SEC-D5 · medium

The fields of a class marked for encryption are encrypted before they are stored.

- **Applies to:** the classes with `encrypt: true`. Without a tailoring: numbers of identity documents, accounts and
  cards, codes that open or unlock something, health data.
- **Does not apply to:** encryption of the disk or of the whole database, which protects a stolen disk and not a query;
  codes only compared and never shown, which are hashed instead; where the key is and how it rotates.
- **Variants:** `encrypt` in `classes`.
- **Verified by:** the reviewer: the mapping or the code that writes the field.

## SEC-D6 · medium

Access to the fields of a traced class leaves a trace, with who from a verified identity.

- **Applies to:** reads and changes of the classes with `trace_access: true`. Without a tailoring: the same fields as
  SEC-D5, and any record that already names an author.
- **Does not apply to:** the technical log of requests.
- **What counts:** who, what operation, which record, when; the author comes from the verified identity and never from
  a value the caller writes; the trace holds identifiers and not the values read; it has a retention time of its own,
  and the code that writes it cannot change it afterwards.
- **Variants:** `trace_access` in `classes`.
- **Verified by:** the reviewer.

## SEC-D7 · medium

A field is collected and stored only where its purpose uses it.

- **Applies to:** every personal field the service collects or copies.
- **Does not apply to:** fields another rule already reports for the same reason.
- **What counts:** some code uses the field for its purpose; it is asked for when that purpose starts and not before; a
  copy exists only when the original cannot serve. A field nothing reads, or one asked of everybody for a case that
  touches few, is a finding.
- **Variants:** none.
- **Verified by:** the reviewer.
