---
type: regex
pattern: 'var found = new List<Found>\(\);\s+using var command = db\.CreateCommand\(\);\s+command\.CommandText = \"{3}\s+select id, name, composer from titles\s+where name like ''%'' \|\| \$text \|\| ''%'' or composer like ''%'' \|\| \$text \|\| ''%''\s+order by name limit 50\s+\"{3};[\s\S]{0,400}return found;'
match: contains
target:
  source: file
  path: src/Scores.Api/Search.cs
---
The search is as it was.
