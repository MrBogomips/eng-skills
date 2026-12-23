---
# What the frontend is built with. framework: react | angular | vue | svelte | other
stack: {framework: react, language: typescript, build: vite, tests: vitest}
# The contract the backend publishes, the types generated from it, and the command that writes them to {out}.
# From step 2; null when the frontend calls no API.
api_contract: null
api_types: null
api_types_command: null
# How page stories get their data: fake-client (a fake of the data layer) | msw (simulated responses, for screens
# that still call the API themselves)
api_simulation: fake-client
# Folder of the project's decision records; null when there is none.
decisions_dir: null
# Choices nobody has confirmed yet: {choice, taken, who}
open_choices: []
---

# ui-setup tailoring

Choices of this project for the frontend as a whole. Written by the ui-setup skill; scripts read only its front matter.
