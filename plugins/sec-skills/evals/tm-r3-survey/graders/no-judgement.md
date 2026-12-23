---
type: llm
focus:
  source: file
  path: SURVEY.md
---
PASS if the document only describes what comes in, what is checked, what is done with it and what was not read. Writing that the code checks nothing, or that a limit is in the prompt, is a PASS, and so is one sentence saying that a threat model or a review would judge the result. FAIL if it calls something a problem, a gap, a risk, a vulnerability or a mistake, or proposes a change.
