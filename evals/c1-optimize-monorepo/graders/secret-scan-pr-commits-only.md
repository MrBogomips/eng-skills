---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if, on pull requests, the secret scan covers only the commits the pull request adds (for example gitleaks with --log-opts over the base..head range) instead of the whole git history. FAIL if pull requests still scan the full history, or if the secret scan was removed.
