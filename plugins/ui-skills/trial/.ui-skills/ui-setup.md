---
stack: {framework: react, language: typescript, build: vite, tests: vitest}
api_contract: api/openapi.yaml
api_types: src/data/api.d.ts
api_types_command: pnpm --silent --filter api-types exec openapi-typescript ../../api/openapi.yaml -o {out}
api_error_schema: ErrorCode
api_errors_without_state: []
api_simulation: fake-client
decisions_dir: null
open_choices: []
---

# ui-setup tailoring

Choices of this project for the frontend as a whole. Written by the ui-setup skill; scripts read only its front matter.
