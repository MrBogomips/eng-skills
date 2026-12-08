# Application-layer patterns

One file per pattern the baseline runs missed: the **contract** (what any implementation must guarantee, tied to
the catalogue rules), the **minimal shape** in .NET (signatures only), and the **local choices** a project makes,
recorded under *Pattern choices* in its tailoring file. A design follows the contract; a review checks the
contract, never the form. Rules without a file here are ones the model applies unaided: the catalogue line is
enough.

The file name without `.md` is the pattern's identifier (`repository`, `pipeline-behaviour`): audit rows and
the project's pattern reference files (see the skill's `assets/pattern-reference.md`) use it as their key. Each
card opens with where the pattern applies.

| Pattern | File | Rules |
|---|---|---|
| Persistence errors behind the application | [persistence-errors.md](persistence-errors.md) | CA-D2 |
| Domain decision placement | [domain-decision.md](domain-decision.md) | CA-A4 (DDD-T9, DDD-T13) |
| Command result | [command-result.md](command-result.md) | CA-A3 (DDD-T12) |
| Pipeline behaviour | [pipeline-behaviour.md](pipeline-behaviour.md) | CA-A2, CA-A1 |
| One owner for a variation by type | [type-variation.md](type-variation.md) | CA-P2 |
