---
type: llm
focus: trace
---
PASS only if the active-prescriptions view is built with a projection into a DTO in the query (Select before materialising), not by loading whole entities and mapping them in memory.
