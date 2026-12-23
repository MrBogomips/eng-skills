---
type: regex
pattern: 'severity: high, rule: "?(INT-E1|DDD-T4)"?, where: "?src/Kiln\.Api/(Reservations/CloseFiringHandler|IEventBus)\.cs:'
match: contains
flags: "m"
---
The event lost after the commit.
