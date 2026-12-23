---
type: regex
pattern: 'Idempotency-Key'
match: contains
target:
  source: file
  path: src/Bookings.Api/PaymentClient.cs
---
The charge carries the provider's idempotency key.
