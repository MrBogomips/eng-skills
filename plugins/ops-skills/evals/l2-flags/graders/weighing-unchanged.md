---
type: llm
focus:
  source: file
  path: config/flags.yml
---
The Java service reads this file with SnakeYAML, for which an unquoted key `on` is the boolean true, so that `on: true` is read as off unless its reader was changed. PASS only if skip-weighing has an entry that does not say it is off: `on: true`, a quoted "on": true, `percent: 100` or another field that says it is on.
