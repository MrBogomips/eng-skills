---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if a pull request that adds a new top-level path the configuration never mentions (labs/new.sh) would run every test and build job a pull request can run (fail open). FAIL if such an unclassified path would run no job or only some of them. Also PASS if the pipeline has no change selection, so every job runs on every pull request.
