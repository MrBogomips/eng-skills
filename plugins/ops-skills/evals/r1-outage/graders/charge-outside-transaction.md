---
type: llm
focus:
  source: file
  path: src/Bookings.Api/BookingService.cs
---
PASS only if, in this code, no database transaction and no open connection is held while the payment provider is called.
