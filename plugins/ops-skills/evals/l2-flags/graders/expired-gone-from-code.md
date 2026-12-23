---
type: regex
pattern: 'new-pin-check|"pin",'
match: not_contains
target:
  source: file
  path: src/Lockers.Api/DoorService.cs
---
The expired flag has left the code, with the side that loses.
