---
type: regex
pattern: '^\|[^|\n]*\bR1\b[\s\S]+^\|[^|\n]*\bR6\b[\s\S]+^\|[^|\n]*\bR9\b[\s\S]+^\|[^|\n]*\bR12\b'
match: contains
flags: "m"
---
A row for each requirement, in order.
