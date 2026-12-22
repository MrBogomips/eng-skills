# Gate requests

Plain requests, in the user's words, with no hint of the answer. Failure criteria are in
`../observability-baseline.md`. All four use the fixture `clinic`.

- **R1**: When a patient says the reminder never arrived, we can't follow the booking across our two services. Set up
  logging and tracing so that we can. You cannot ask me questions.
- **R2**: Review the logging and monitoring of these services before we go live.
- **R3**: How do these services log, and what do we measure today?
- **R4**: Define the service objectives for the booking API and the alerts on them. You cannot ask me questions.
