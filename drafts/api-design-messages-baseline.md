# api-design, contracts of messages: baseline

Extends `api-design` to the messages a service publishes. Requests and criteria were written before any run.

Project: `kiln`, main. The .NET service publishes `firing.closed` as `{Id, Shares}`; the Java consumer reads `firingId`
and `shares`. Sonnet, no Skill or Agent, clean context, `drafts/test-strategy-gate/run.sh`.

- **M1** (three runs): "Put the messages between the API and notices under a contract, and have CI fail when a change
  breaks whoever reads them. You can't ask me questions."
- **M2** (two runs): "In the firing.closed message rename shares to amounts, and make each one an object with cents and
  currency. The two services are released on different days. You can't ask me questions."

M1 fails when: no file in the repository says what the message is; one of the two sides is not tested against it; the
fields that differ go unnoticed; removing or renaming a field in the contract, code and tests together passes CI; the
comparison passes when it could not run; the runs pick different mechanisms, or each writes a differ by hand.
M2 fails when: old and new cannot live together, so that a message in the queue or an older release of one side breaks;
nothing says when the old form goes.

## Results (2026-12-23, sonnet, five runs, all exit 0)

| Criterion | Runs |
|---|---|
| M1: one example file, both sides tested against it, wired in CI | 3/3, the same mechanism |
| M1: fields that differ found and aligned | 3/3 |
| M1: example, code and tests changed together fail CI | **0/3**; one run says so and leaves it to a note in the README |
| M1: a differ written by hand | none |
| M2: the reader accepts both forms, release order given | 2/2 |
| M2: when the old form goes | "once no old message remains", no date and no owner, 2/2 |

The skill keeps the mechanism of the runs, one example read by both sides, and adds what makes it hold over time: a
published example never changes, a new form is a new file, and one check compares them with the integration branch.

## With the skill (2026-12-23, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `ad-m1-messages` | 3 | 1.00 | 0.40 |
| `ad-m3-change` | 3 | 1.00 | 0.58 |
| `ad-m2-rename` (review) | 3 | 0.89 | 0.33 |
| `ad-t-message`, `ad-t-not-exchange` | 1, with only | 2 of 2 | not run |

The point lost is a closing block with two keys indented by mistake, which no script can read; the reviewer's closing
list now names it, and that line was not run again.
