---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if a pull request that changes only docs/loans.md and README.md would run no test, build or image job (no go test or build, pnpm test or build, pytest, or Docker build); a change-detection job and an aggregate status job may still run. FAIL if any of those jobs would run, including when the pipeline has no change selection.
