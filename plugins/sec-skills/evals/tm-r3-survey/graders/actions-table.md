---
type: regex
pattern: "^\\| # \\| Action \\| Arguments the language model chooses \\| What the code checks on them \\| Where \\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
What the agent can do is in the fixed table.
