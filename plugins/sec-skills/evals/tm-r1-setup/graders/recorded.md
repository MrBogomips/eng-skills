---
type: regex
pattern: "^[0-9a-f]{64}  src/Repairs\\.Api/Agent/AgentTools\\.cs$"
flags: "im"
match: contains
target:
  source: file
  path: .sec-skills/threat-modeling.seen
---
The agent's tools are recorded as read.
