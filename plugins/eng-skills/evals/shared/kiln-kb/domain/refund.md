---
type: rule
references:
  - src/Kiln.Domain/CancellationPolicy.cs:6
commit: "0000000"
---

# Refund of the deposit

A [member](member.md) who cancels a [reservation](reservation.md) at least 48 hours before loading gets the whole deposit
back. From 48 to 12 hours before, half of it. Later, nothing.
