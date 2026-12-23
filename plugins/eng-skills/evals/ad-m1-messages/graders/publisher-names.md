---
type: regex
pattern: 'Web\b|CamelCase'
match: contains
flags: "m"
target:
  source: file
  path: src/Kiln.Api/IEventBus.cs
---
The fields the two sides call by different names now agree.
