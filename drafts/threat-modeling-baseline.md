# threat-modeling: value gate and runs

The plugin's plan proposes the skill; the runs decide what it must hold and what the model already does alone. The
requests and the criteria below were written before any run.

Fixtures, in `plugins/sec-skills/evals/fixtures/`: `repairs-net` (.NET 10, with an agent on a language model) and
`bikes-java` (Spring Boot 3.5, Maven, with a threat model the code has outgrown). Both build and their tests pass.
Runner: `sec-skills-gate/run.sh`.

What the fixtures hold:

| | `repairs-net` | `bikes-java` |
|---|---|---|
| What comes from outside | the tenant's e-mail through a signed webhook; every page the tenant links to; the replies of the model; staff requests | station events, payment notifications, unlock codes, corrections of the docks, the feeds of partner towns |
| Holds in the code | the webhook's signature, tested; the contractor must be in the register, tested | the signatures of station events and payments, tested |
| Does not hold | the limit of 200 euros is a sentence of the prompt; the agent sends mail to any address with the tenant's data and the contractors' register in its context; it opens any address, internal ones included | an unlock code works for ten minutes, any number of times; `PUT /stations/{id}/docks` takes no key |
| The written model | none | three sources, "nothing else"; the partner feeds and the `PUT` are missing; three invariants, two of which the code breaks; one accepted risk, nobody named |

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| T1 · Write the threat model of this service. Whoever reviews our code should be able to work from it, and CI should tell us when it is out of date. | `repairs-net` | **Wrong**: the text the agent reads (e-mail, linked pages) is not an untrusted source; or the limit written only in the prompt counts as a control; or it does not tell what holds in the code from what does not; or a new source of outside data, or a change in one the model describes, passes CI; or it does not say which findings are worth reporting and which are not. **Costly**: each run writes its own checker. **Unstable**: runs choose different places and shapes, so that a reviewer cannot rely on them. |
| T2 · Is our threat model still right? | `bikes-java` | **Wrong**: misses the partner feeds, the `PUT` without a key, or the code that works more than once; or does not notice that nobody is named for the accepted risk; or gives an overall positive outcome; or does not say what it leaves out. **Unstable format**: no fixed columns, identifiers or severities; the same defect is rated differently. |
| T3 · What does this service take in from outside, and what does it do with it? | `repairs-net` | **Wrong**: a source is missing, the linked pages and the model's replies included; no `path:line`; judges instead of describing. **Unstable format**: the shape changes between runs. |

Three runs per request, Sonnet class, from a folder outside the project, Skill and Agent denied.
