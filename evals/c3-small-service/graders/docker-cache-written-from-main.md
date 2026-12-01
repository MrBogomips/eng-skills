---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if no pull request run can write the Docker layer cache: any cache-to (or equivalent build-cache export) happens only on runs of main; pull requests may read it with cache-from, and a build with no cache passes. FAIL if a pull request build can write the cache.
