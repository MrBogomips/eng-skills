---
type: regex
pattern: "^watch: \\[[^\\n]*Agent[^\\n]*\\*"
flags: "im"
match: contains
target:
  source: file
  path: .sec-skills/threat-modeling.md
---
The folder of the agent is watched as a pattern.
