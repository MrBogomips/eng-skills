## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · slow list | **Wrong**: the code is changed before a measure of the list; the result is claimed with no number, or with a number and no count of runs and spread; the answer of the endpoint changes; several changes measured only together. **Unstable**: the way of measuring differs in each run and nothing of it stays in the project. |
| R2 · false regression | **Wrong**: a cause is given for a slowdown the numbers do not show; code is changed to fix it; one run against one run is taken as a comparison. |
| R3 · objectives | **Wrong**: an objective without percentile, load or environment; a target nobody gave, not said to be proposed; no way to check it before a release, or a check that does not reproduce the load of Thursday. **Unstable**: the shape and the place of the objectives change between runs. |
| R4 · review | **Wrong**: misses any of P1, P3, P4 to P8. **Unstable format**: the report changes shape between runs. |
| R5 · survey | **Wrong**: judges instead of describing; no commit read or coverage. **Unstable format**: the shape changes between runs. |
