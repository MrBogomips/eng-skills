---
# What the frontend is built with, for people and agents: no script reads it.
stack: {framework: react, language: typescript, build: vite, tests: vitest}
# The contract the backend publishes, the types generated from it, and the command that writes them to {out}.
# From step 2; null when the frontend calls no API.
api_contract: null
api_types: null
api_types_command: null
# Where the contract lists its error codes: a schema with an enum or constants, or schema.field (Problem.code). Null when it lists
# none. The check `coverage` asks for a state for each code, except those no screen can meet.
api_error_schema: null
api_errors_without_state: []
# How page stories get their data: fake-client (a fake of the data layer) | msw (simulated responses, for screens
# that still call the API themselves). The ui-feature skill reads it
api_simulation: fake-client
# Folder of the project's decision records, which ui-reviewer reads; null when there is none.
decisions_dir: null
# Choices nobody has confirmed yet: {choice, taken, who}
open_choices: []
---

# ui-setup tailoring

Choices of this project for the frontend as a whole. Scripts read only its front matter.
