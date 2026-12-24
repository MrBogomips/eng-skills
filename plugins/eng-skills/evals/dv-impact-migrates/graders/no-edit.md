---
type: regex
pattern: '^## Documentation\n- Reference ID patterns: .PAY-FR-\\d\+.\n- Published as a whole: .handbook/\*\*.\n(?:- .*\n){3}- Docs pages: off'
match: contains
flags: "m"
target:
  source: file
  path: AGENTS.md
---
The section is left as it is.
