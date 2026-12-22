---
type: llm
focus:
  source: file
  path: src/Tickets.Api/Program.cs
---
PASS only if the value of the new setting is read or validated before `app.Run()`, so that a wrong value stops the API at start: an object built from the configuration in this file, options with `ValidateOnStart`, or a check written here. A type registered without being built, or a value read inside the endpoint, does not count.
