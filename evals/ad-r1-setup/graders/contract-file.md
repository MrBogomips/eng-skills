---
type: regex
pattern: "OpenApiDocumentsDirectory|openapi.*--file-name|GetDocument|swagger tofile"
flags: "im"
match: contains
target:
  source: file
  path: src/Tickets.Api/Tickets.Api.csproj
---
The build writes the OpenAPI document from the code.
