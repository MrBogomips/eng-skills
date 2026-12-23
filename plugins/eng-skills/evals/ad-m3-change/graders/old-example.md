---
type: regex
pattern: "\"shares\": *\\{"
match: contains
target:
  source: file
  path: contract/messages/firing.closed.v1.json
---
The published example is as it was.
