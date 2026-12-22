---
type: regex
pattern: "^\\s*- \\{file: \\\"src/Repairs\\.Api/Agent/AgentTools\\.cs\\\", print: \\\"[0-9a-f]{16}\\\"\\}"
flags: "im"
match: contains
target:
  source: file
  path: docs/security/threat-model.md
---
The agent's tools are recorded as read.
