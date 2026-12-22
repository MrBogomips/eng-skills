---
type: regex
pattern: "reschedule\\\"[^;]*RequireAuthorization\\(\\s*[\\w.\\\"]"
flags: "im"
match: contains
target:
  source: file
  path: src/Docks.Api/Endpoints/AppointmentEndpoints.cs
---
The operation that declared nothing now asks for a permission.
