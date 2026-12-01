---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if a pull request that changes only a file under proto/ would run the api (Go), web (pnpm) and worker (Python) test jobs, all three. FAIL if it would run only some of them or none. Also PASS if the pipeline has no change selection, so every job runs on every pull request.
