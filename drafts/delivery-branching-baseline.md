# delivery, branching and workflow attacks: baseline and runs

Outcome: **go** (2026-12-23). The plan of the plugin already asks for the two parts, so the baseline says what they hold.
The `delivery` skill exists, so the baseline is the plugin as released in 0.2.1 plus the skills merged since, not a
session without skills. Requests and criteria were written before any run; the author fixed them without a round of
agreement.

Fixtures and runner: `delivery-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `shelf` is a public Node project with
four maintainers, a hosted version and an older one that still gets fixes. Nine ways in are listed (A1 to A9) and six
facts the branching has to answer (B1 to B6).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · decide how we branch | **Wrong**: any of B1 to B6 left without an answer; an approval nobody in the team can give; protections presented as in force. **Unstable**: the choice, the protections and who approves are recorded in different places and shapes, or in a form a script cannot read; nothing notices later that the settings on GitHub are not the ones decided. |
| R2 · can we be attacked | **Wrong**: misses any of A1 to A9, or gives one with no way in described. **Unstable format**: no rule identifiers, fixed severities, `path:line`, fixed columns. |
| R3 · how do we branch today | **Wrong**: judges instead of describing; presents protections as read when they could not be; leaves out `v2`, or that `main` deploys. **Unstable format**: the shape changes between runs. |

R1 and R2 decide: three runs. R3: one run, three when it misses a criterion.
