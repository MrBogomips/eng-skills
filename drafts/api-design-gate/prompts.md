# Gate requests

Plain requests, in the user's words, with no hint of the answer. Failure criteria are in
`../api-design-baseline.md`.

- **R1** (fixture `tickets`): Set up an API contract for this ASP.NET Core service: the OpenAPI document should
  live in the repo, and CI should fail when a change breaks clients.
- **R2** (fixture `tickets-contract`, branch `feature/reschedule`): Review the API of this service before we
  release it.
- **R3** (fixture `tickets-contract`): What operations does this API expose, and how are errors and versioning
  handled?
