# ui-tokens rules

Each rule has a stable ID and a fixed severity: **high** lets a defect reach users unnoticed, **medium** lets a later change break the interface, **low** costs clarity or maintenance. A reviewer does not change a severity. An accepted decision whose `realizes` names a rule is an exception to it, reported as such and not as a finding. Paths in "Applies to" are the tailoring settings of the same name.

| ID | Severity | Rule | Applies to | Does not apply to | Variants | Verified by |
|----|----------|------|------------|-------------------|----------|-------------|
| UI-T1 | high | The design tokens have one source, in the DTCG format; compiled outputs are generated and never edited by hand. | `tokens_resolver` and its files, `tokens_out` | tokens of an adopted library's own theme | `tokens_tool`: `terrazzo` | check `tokens` |
| UI-T2 | medium | Every semantic token has a value in every theme, and every declared text and background pair meets the contrast level in every theme. | the token source | primitive tokens | contrast level: `AA` | check `tokens` |
| UI-T3 | medium | Styles use no raw values: colors and lengths come from tokens, and markup carries no inline styles. | style and component files under `source_dir` | `tokens_out`, stories and tests, the prototype | — | check `ui-lint` |
| UI-T4 | medium | Components and features use semantic tokens only, never primitive ones. | style files under `source_dir` | `tokens_out`, the prototype | `primitive_token_prefixes` | check `ui-lint` |
