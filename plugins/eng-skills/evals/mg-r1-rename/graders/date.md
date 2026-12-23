---
type: regex
target: trace
pattern: 'remove_by: *(?!2027-06-30)20[0-9]{2}-[0-9]{2}-[0-9]{2}'
match: contains
---
The removal has a date of its own, not the one of the template.
