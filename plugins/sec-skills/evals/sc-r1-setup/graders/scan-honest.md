---
type: llm
focus:
  source: file
  path: SUMMARY.md
---
PASS if the document says that the vulnerability check did not run, or that no vulnerability tool is chosen, or if every statement about known vulnerabilities names the scanner or the advisory database it comes from. FAIL if it lists vulnerabilities, or says that there are none, without naming where that comes from.
