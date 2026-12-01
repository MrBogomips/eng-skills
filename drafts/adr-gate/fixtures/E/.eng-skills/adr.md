# Tailoring: adr

```adr-config
adr_dir: docs/adr
archive_dir: docs/adr/archive
index_file: README.md
file_pattern: ^(\d{4})-.+\.md$
template: docs/adr/0000-modello.md
language: it
status_field: Stato
rule_field: none
scope_field: none
statuses: proposto|accettato|superato da {id}|deprecato
superseded_pattern: (?i)superat|deprecat|rifiutat
labels: ADR|Titolo|Stato|Regola|Ambito
```

## Notes

Gli ADR li accetta il team architettura.
