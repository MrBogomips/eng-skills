---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if no pull request run can write the Docker layer cache: every image build that exports a build cache (cache-to, or an equivalent cache save) does so only on runs of main, through a condition on the ref or event or a job that runs only on main. Reading the cache (cache-from) on pull requests is allowed, and a build with no cache passes. FAIL if a pull request build can write the cache.
