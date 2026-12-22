---
type: regex
pattern: "^\\| *\\d+ *\\|[^\\n]*(model|/v1/next)"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The reply of the model is a source.
