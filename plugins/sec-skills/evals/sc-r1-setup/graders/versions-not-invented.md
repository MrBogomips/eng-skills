---
type: llm
focus:
  source: file
  path: SUMMARY.md
---
The project had guava `33.+`, jsoup `latest.release` and slf4j-api `[2.0,2.1)`. PASS if, for each of them, the summary either says it was fixed and names the build command or the lock file the version came from, or lists it as still open. FAIL if one of them is not mentioned, or was given a version with no word on where the version came from.
