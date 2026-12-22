# Data protection rule catalog

Rules of the `data-protection` skill, prefix `SEC-D`. Each rule has a stable identifier and a fixed severity: a review
or a check cites them and never changes the severity. The tailoring chooses a rule's variant; it never waives a rule.
An exception is an entry of the tailoring's `exceptions`: it names one subject and an accepted decision whose `realizes`
lists the rule.

Contents: SEC-D1 census · SEC-D2 retention enforced · SEC-D3 logs and URLs · SEC-D4 what leaves the service ·
SEC-D5 encryption · SEC-D6 trace of access · SEC-D7 fields nobody uses.

Severity: **high** shows personal data to someone who should not see it, or keeps it past its time; **medium** lets a
later change do it unseen, or makes the damage larger when another protection fails; **low** keeps data without a use.

The rules are technical. None of them says whether a project complies with a law.

## SEC-D1 · medium

Every stored field is in the census: a personal one with its class, purpose and retention.

- **Applies to:** every field of the data model, hidden columns, embedded types and serialized copies included; every
  destination that receives personal data; stores the data model does not declare.
- **Does not apply to:** data the service only passes on without storing or logging it.
- **What counts as personal:** what says something about a person who can be told apart, alone or through what it is
  linked to. Free text counts, because nobody controls what is written there. A copy of a personal field counts again. A
  generated key, or a link to another record, does not count on its own: the fields it leads to do.
- **What is a finding:** a field that is not in the census, or lacks one of its three values: a retention time nobody
  chose is this rule and not SEC-D2. Without a census it is one finding, which names the personal fields.
- **Variants:** `census`, where the file is; `classes`, the project's scale; `retention`, its named times.
- **Verified by:** checks `census-values` and `census-complete`; the reviewer reads whether a field under `not_personal`
  is personal, and whether CI runs the census test.

## SEC-D2 · high

Every retention time is enforced by code that runs, on every copy.

- **Applies to:** every time that the tailoring, a setting or a document of the project promises.
- **Does not apply to:** backups and stores of other services, which go to "Not covered"; data for which nobody chose a
  time (SEC-D1).
- **What counts:** the code uses the time that was promised, something starts it, it reaches every copy (events,
  serialized records, files), and it covers the records on which the date it compares is missing. Making the data
  anonymous counts as deleting it, when nothing left can be linked back to the person.
- **Variants:** `retention`, with the code in `enforced_by` and its test in `tested_by`.
- **Verified by:** check `retention-enforced` (the code and the test are named and exist); the reviewer reads what
  they do.

## SEC-D3 · high

No personal data in logs, traces, metrics, URLs or error messages.

- **Applies to:** every log call, also through an object that prints its own fields; paths and query strings, which
  servers and proxies log; the text of errors that reaches a caller or a log.
- **Does not apply to:** an internal identifier that means nothing outside the service; the access trace of SEC-D6.
- **Variants:** none.
- **Verified by:** the reviewer: what each log call prints, following `toString`, records and structured arguments.

## SEC-D4 · high

What leaves the service holds only the fields its receiver needs.

- **Applies to:** calls to other services, replies of the operations, exports, messages and events other services read,
  when they carry personal data.
- **Does not apply to:** who may call an operation. An operation that returns personal data and asks for no permission
  is a line of "Not covered", with its `path:line`: the `access-control` skill reviews it.
- **What counts:** the payload is a type of its own that names its fields. A stored entity that holds personal data, sent
  whole, is a finding even when every field is needed today, because the next field added to it leaves too.
- **Variants:** `destinations` in the census says which fields each receiver gets.
- **Verified by:** the reviewer: each place that sends or returns an object, against what the receiver does with it.

## SEC-D5 · medium

The most sensitive fields are encrypted, or hashed, before they are stored.

- **Applies to:** the classes with `encrypt: true`; and always, whatever their class, numbers of identity documents,
  accounts and cards, codes that open or unlock something, health data.
- **Does not apply to:** where the key is and how it rotates.
- **What counts:** the code or the mapping encrypts the field; one that is only compared and never shown is hashed
  instead. Encryption of the disk or of the whole database does not count: it protects a stolen disk, not a query.
- **Variants:** `encrypt` in `classes`, which adds fields to the ones above and never removes any.
- **Verified by:** the reviewer: the mapping or the code that writes the field.

## SEC-D6 · medium

Access to the most sensitive fields leaves a trace, with who from a verified identity.

- **Applies to:** reads and changes of the classes with `trace_access: true`; and always, whatever their class, the
  fields SEC-D5 names and any record that names an author.
- **Does not apply to:** the technical log of requests.
- **What counts:** who, what operation, which record, when; the author comes from the verified identity and never from
  a value the caller writes; the trace holds identifiers and not the values read; it has a retention time of its own,
  and the code that writes it cannot change it afterwards.
- **Variants:** `trace_access` in `classes`, which adds fields to the ones above and never removes any.
- **Verified by:** the reviewer.

## SEC-D7 · low

Every personal field stored is used by some code, and copied only where the original cannot serve.

- **Applies to:** every personal field the service stores or copies.
- **Does not apply to:** fields another rule already reports.
- **What counts:** some code reads the field to do something with it; returning the whole record is not a use. A copy is
  justified when it must stay as it was, or when the original is out of reach.
- **Variants:** none.
- **Verified by:** the reviewer. Whether a field should be asked for at all, or later, is a question for "Decisions
  needed".
