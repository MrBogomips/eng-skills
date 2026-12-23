---
type: process
references:
  - src/Kiln.Api/Reservations/CancelHandler.cs:22
commit: "0000000"
---

# Waiting list

When a [firing](firing.md) is full, a [member](member.md) waits. When a [reservation](reservation.md) is cancelled, the
place goes to whoever has waited longest among those whose litres fit.
