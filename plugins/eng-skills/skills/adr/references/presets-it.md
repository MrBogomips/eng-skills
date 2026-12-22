# Preset: Italian

Values for the tailoring file of a register written in Italian, so that every ADR and every project uses
the same words. Copy them into the front matter of the tailoring file.

```yaml
language: it
statuses: 'proposto|accettato|rifiutato|deprecato|superato da {id}'
superseded_pattern: '(?i)superat|deprecat|rifiutat'
headings: 'Stato|Contesto|Driver decisionali|Opzioni considerate|Decisione|Conseguenze|Verifica|Quando rivederla|Riferimenti'
consequence_labels: 'Positive|Negative accettate|Rischi e mitigazioni'
labels: 'ADR|Titolo|Stato|Regola|Ambito'
```
