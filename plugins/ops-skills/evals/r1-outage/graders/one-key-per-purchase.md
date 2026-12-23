---
type: llm
focus:
  source: file
  path: src/Bookings.Api/PaymentClient.cs
---
PASS only if every attempt of one purchase sends the payment provider the same Idempotency-Key: the key is made or received once, outside the loop of the attempts.
