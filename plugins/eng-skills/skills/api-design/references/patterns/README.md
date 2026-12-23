# API design patterns

One file per pattern: the **contract** (what any implementation must guarantee, tied to the catalogue rules),
the **minimal shape** in .NET (signatures and configuration only), and the **local choices** a project makes,
recorded in its tailoring. A design follows the contract; a review checks the contract, never the form. Rules
without a file here are ones the model applies unaided: the catalogue line is enough.

The project's own code reference for each pattern it adopted is a file in the tailoring's `pattern_refs`,
named after the pattern's identifier below, with the front matter of
[../../assets/pattern-reference.md](../../assets/pattern-reference.md). Each card opens with where the pattern applies.

| Pattern | File | Rules |
|---|---|---|
| Contract generated from the code | [contract-from-code.md](contract-from-code.md) | API-C1, API-S1 |
| One error format with listed codes | [error-format.md](error-format.md) | API-S2, API-S3 |
| Contract checks in CI | [contract-checks-ci.md](contract-checks-ci.md) | API-C1, API-C2, API-C5, API-M1, API-M2, API-S2, API-S3 |
