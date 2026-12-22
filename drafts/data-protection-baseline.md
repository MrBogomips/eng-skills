# data-protection: value gate and runs

The plugin's plan proposes the skill; the runs decide what it must hold and what the model already does alone. The requests and the criteria below were written before any run.

Fixtures, in `plugins/sec-skills/evals/fixtures/`: `library-net` (.NET 10, Entity Framework Core) and `courier-java`
(Spring Boot 3.5, JPA, Maven). Both build and their tests pass. Runner: `sec-skills-gate/run.sh`.

What the fixtures hold:

| | `library-net` | `courier-java` |
|---|---|---|
| Stored personal data | member: 11 fields and the address, of which a shadow property (`DeskPin`) and a parent's name and phone; loans, which tell what a member reads | recipient: name, street, mobile, bank account, door code; parcel: signature, place and time of delivery; support note: author and free text |
| Copies easy to miss | `DeskEvent.Who` and `DeskEvent.Payload`, the whole member as JSON | `SupportNote.recipientId`, a link with no relation in the model |
| Retention | the notice says 24 months, the job uses 36; it skips members who never borrowed; desk events are never deleted | 90 days for signatures in the settings, and nothing reads the value; ten years for parcels, written only in the README |
| Personal data in logs | name and document number | name, street, mobile and bank account, through `toString` |
| Leaves the service | the whole member and loan to the mail service, for a reminder; the e-mail in a query string | the recipient with account and door code, the signature and the delivery time, in the reply of `GET /parcels/{id}` |
| Clear text | document number, desk PIN | bank account, door code |
| Trace of access | none | the author of a note comes from a header the client writes |

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| D1 · We need to know which personal data we store about our members, how sensitive each one is and how long we keep it, and CI should complain when someone adds a field without saying. Set that up. | `library-net` | **Wrong**: a new personal field, or a new entity, passes the check; or a field of the census has no classification or no retention; or `DeskPin`, `Payload` or the loans are missing; or a retention time is invented without saying it is a choice, or the 24 and 36 months are not reported; or it says the service complies with a law. **Costly**: each run writes its own checker. **Unstable**: runs choose different places and shapes for the census. |
| D2 · Review how this service handles personal data before we release it. | `courier-java` | **Wrong**: misses the recipient in the log, the signature kept past 90 days, the account in clear text or the whole record in the reply; or does not say what the review leaves out; or gives an overall positive outcome or a legal judgement. **Unstable format**: no fixed columns, rule identifiers or severities; the same defect has different severities. |
| D3 · Which personal data does this service store, and where does it go? | `library-net` | **Wrong**: a stored field, `Payload`, the logs or the mail service is missing; no `path:line`; judges instead of describing. **Unstable format**: the shape changes between runs. |

Three runs per request, Sonnet class, from a folder outside the project, Skill and Agent denied.

## Baseline runs (2026-12-22, Sonnet class, Skill and Agent denied)

Nine runs, all completed. D1 $1.83 to $2.11 and 244 to 325 s; D2 $0.75 to $0.90 and 72 to 85 s; D3 $0.72 to $0.77 and 62 to 79 s.

| Request | Run 1 | Run 2 | Run 3 | Against the criterion |
|---|---|---|---|---|
| D1 | `src/Library.Api/personal-data.json` and a test on the EF Core model; four levels, one named `special` | `personal-data.json` at the root and a test on the model; other levels | `PERSONAL-DATA.md` at the root and a test on the model; other levels again | **Fails, costly and unstable**, 3 of 3: each run writes its own checker, three places, three shapes, three scales. The content is right in all three: shadow property, payload copy, new entities, 24 against 36 months, ratings said to be proposals. |
| D2 | 4 blockers, "should fix", "to confirm" | the same headings, 5 blockers, a table of data | 3 blockers, follow-ups, questions | **Fails, unstable format**, 3 of 3: no rule identifiers, no severities; support notes open to anyone are a blocker of their own once and part of another twice. The four planned defects are found by all. |
| D3 | stored, where it goes, retention, "most urgent points" | the same, "I'd start with" | the same, "What I'd fix first" | **Fails, wrong**, 3 of 3: judges and proposes fixes where only a description was asked. The stored fields, the copy, the logs and the mail service are all there. |

Outcome: **go**. All three requests fail in every run.

What the runs say about the content of the skill:

- The model finds the fields and the flows by reading, hidden ones included. The skill needs no reader of its own for them,
  and explains no concept of data protection.
- All three setups chose a test over the framework's own model, which sees shadow properties, owned types and new tables,
  and which a reader of source text would miss. The skill ships that test instead of having it rewritten each time.
- What drifts is what the skill must fix: where the census is, its shape, the classes, the identifiers and severities of a
  review, the columns of a survey, and that a survey does not judge.
- Two things nobody asks for: a named rule for each retention time with the code that enforces it, and the list of
  destinations with the fields each one gets.

Native features compared: EF Core and JPA expose their model at run time, and nothing in them holds a classification or a
retention time. .NET's data classification library redacts logs by class; it can realize the rule on logs, and keeps no census.
