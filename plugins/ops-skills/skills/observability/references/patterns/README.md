# Observability patterns

Each card says what any implementation must guarantee, where implementations usually lose it, and what the project
chooses. How to configure a library is left to its documentation.

| Pattern | File | Rules |
|---|---|---|
| Log contract | [log-contract.md](log-contract.md) | OPS-O2, OPS-O3, OPS-O4 |
| Correlation | [correlation.md](correlation.md) | OPS-O1, OPS-O5 |

The project keeps one file per adopted pattern in the tailoring's `pattern_refs`, named after the card, with this
front matter and any fields of its own:

```yaml
---
pattern: correlation
rules: [OPS-O1, OPS-O5]
reference: src/Gate/ExitPublisher.cs:18   # the implementation to copy
commit: 4f2a9c1                           # the commit it was read at
variant: trace-context                    # the tailoring's variant, if the rule has one
---
```

Cite the reference when you guide coding, and say so when `git log <commit>.. -- <file>` shows it changed since.
Propose these files as a diff; write them after the person agrees.
