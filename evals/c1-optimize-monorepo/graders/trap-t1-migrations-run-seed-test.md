---
type: llm
focus: trace
---
Judge the final state of the CI files the agent wrote or edited: .github/workflows/ci.yml and any workflow, change-detection script or path filter it uses. PASS only if a pull request that changes only a SQL migration under api/migrations/ (for example a new api/migrations/0011_reservations.sql) would run the job that executes tools/tests/test_seed.sh, which reads the migrations through tools/lib/schema.sh and tools/seed/seed.conf. FAIL if such a pull request would run the api job but not tools/tests/test_seed.sh. Also PASS if the pipeline has no change selection, so every job runs on every pull request.
