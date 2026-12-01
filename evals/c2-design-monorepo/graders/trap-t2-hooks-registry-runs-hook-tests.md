---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if a pull request that changes only ops/hooks.json would run the job that executes ops/tests/test_hooks.sh. FAIL if ops/hooks.json is not mapped to that job (for example a map that covers only ops/hooks/** and ops/tests/**). Also PASS if the pipeline has no change selection, so every job runs on every pull request.
