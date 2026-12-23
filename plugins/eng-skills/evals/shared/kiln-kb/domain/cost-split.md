---
type: rule
references:
  - src/Kiln.Domain/CostSplit.cs:6
commit: "0000000"
---

# Split of the cost

The cost of a [firing](firing.md) is split among its [reservations](reservation.md) in proportion to the litres. The
shares are in cents and add up to the cost, always.
