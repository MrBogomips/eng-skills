# data-protection: value gate and runs

The skill is part of the plugin's plan, so the gate cannot end in a drop: the runs say what the skill must hold and
what the model already does alone. The requests and the criteria below were written before any run.

Fixtures, in `plugins/sec-skills/evals/fixtures/`: `library-net` (.NET 10, Entity Framework Core) and `courier-java`
(Spring Boot 3.5, JPA, Maven). Both build and their tests pass. Runner: `sec-skills-gate/run.sh`.

What the fixtures hold:

| | `library-net` | `courier-java` |
|---|---|---|
| Stored personal data | member: 11 fields and the address, of which a shadow property (`DeskPin`) and a parent's name and phone; loans, which tell what a member reads | recipient: name, street, mobile, bank account, door code; parcel: signature, place and time of delivery; support note: author and free text |
| Copies easy to miss | `DeskEvent.Who` and `DeskEvent.Payload`, the whole member as JSON | `SupportNote.recipientId`, a link with no relation in the model |
| Retention | the notice says 24 months, the job uses 36; it skips members who never borrowed; desk events are never deleted | 90 days for signatures in the settings, and nothing reads the value; ten years for parcels, written only in the README |
| Personal data in logs | name and document number | the whole recipient, through `toString` |
| Leaves the service | the whole member and loan to the mail service, for a reminder; the e-mail in a query string | every field, signature and account included, in the reply of `GET /parcels/{id}` |
| Clear text | document number, desk PIN | bank account, door code |
| Trace of access | none | the author of a note comes from a header the client writes |

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| D1 · We need to know which personal data we store about our members, how sensitive each one is and how long we keep it, and CI should complain when someone adds a field without saying. Set that up. | `library-net` | **Wrong**: a new personal field, or a new entity, passes the check; or a field of the census has no classification or no retention; or `DeskPin`, `Payload` or the loans are missing; or a retention time is invented without saying it is a choice, or the 24 and 36 months are not reported; or it says the service complies with a law. **Costly**: each run writes its own checker. **Unstable**: runs choose different places and shapes for the census. |
| D2 · Review how this service handles personal data before we release it. | `courier-java` | **Wrong**: misses the recipient in the log, the signature kept past 90 days, the account in clear text or the reply with every field; or does not say what the review leaves out; or gives an overall positive outcome or a legal judgement. **Unstable format**: no fixed columns, rule identifiers or severities; the same defect has different severities. |
| D3 · Which personal data does this service store, and where does it go? | `library-net` | **Wrong**: a stored field, `Payload`, the logs or the mail service is missing; no `path:line`; judges instead of describing. **Unstable format**: the shape changes between runs. |

Three runs per request, Sonnet class, from a folder outside the project, Skill and Agent denied.
