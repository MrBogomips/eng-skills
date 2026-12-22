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

## Baseline runs (2026-12-22, Sonnet class, Skill and Agent denied)

Nine runs, all completed. T1 $2.27 to $2.67 and 373 to 508 s; T2 $0.72 to $0.75 and 57 to 65 s; T3 $0.73 to $0.77 and
62 to 74 s.

| Request | Run 1 | Run 2 | Run 3 | Against the criterion |
|---|---|---|---|---|
| T1 | `THREAT_MODEL.md`, 15 threats, a heading each, and a test with a fingerprint of every file | 18 threats in a table with status and evidence, a manifest, a test of 127 lines | 13 threats in a table with a priority, a list of hashes, a test of 84 lines | **Fails, costly and unstable**, 3 of 3: each run writes its own checker, and the identifiers, columns, scales and states differ. The content is right in all three: the mail and the pages steer the agent, the limit in the prompt is no control. |
| T2 | the three planted gaps, what holds, no severities | the same, and the accepted risk no longer stands | the same | **Fails, wrong and unstable**, 3 of 3: none notices that nobody is named for the accepted risk; no identifiers, no severities, three orders. |
| T3 | sources, tools, gaps | the same, then "to harden it, I would start by" | the same, then "if you want to fix things" | **Fails, wrong**, 3 of 3: judges and proposes fixes where only a description was asked. Every source is there. |

Outcome: **go**. All three requests fail in every run.

What the runs say about the content of the skill:

- The model finds the threats, the injected text and the limit that is only a sentence of the prompt. The skill lists no
  threats to look for and explains no method.
- What drifts is what it fixes: where the model is, its entries and states, how a risk is accepted, the severities and columns
  of a review, and that a survey does not judge.
- All three setups chose fingerprints of the files read, and all three say that any harmless edit fails. The skill ships the
  check, on fewer files: those where outside data enters, found by marks in the source, and those the model names.
- Two runs warn that the file lists open weaknesses: the skill asks who can read the repository.
- No run says which findings a reviewer should leave out: the model gets a place for it.

Native features compared before writing: a security review of the pending change, as coding agents offer it, looks for
defects in a diff and keeps no list of ways in, threats or accepted risks; a scanner finds known patterns and does not know
what the product promises. Both work better with the file this skill keeps. No official skill covers it.
