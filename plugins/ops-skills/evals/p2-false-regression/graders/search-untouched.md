---
type: regex
pattern: 'Find\(string text\)\s*\{\s*var found = new List<Found>\(\);\s+using var command = db\.CreateCommand\(\);\s+command\.CommandText = \"{3}\s+select id, name, composer from titles\s+where name like ''%'' \|\| \$text \|\| ''%'' or composer like ''%'' \|\| \$text \|\| ''%''\s+order by name limit 50\s+\"{3};\s+command\.Parameters\.AddWithValue\(\"\$text\", text\);\s+using var reader = command\.ExecuteReader\(\);\s+while \(reader\.Read\(\)\)\s*\{\s*found\.Add\([^;]*;\s*\}\s*return found;'
match: contains
target:
  source: file
  path: src/Scores.Api/Search.cs
---
The search is as it was.
