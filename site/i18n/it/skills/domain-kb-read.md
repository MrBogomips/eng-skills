---
title: "Skill domain-kb-read: interrogare il dominio"
description: "Risponde alle domande sul business a partire dalla knowledge base di dominio e dice dove la base e il codice si contraddicono."
source: "plugins/eng-skills/skills/domain-kb-read/README.md"
sourceHash: "sha256:9cb1595d4911fc5bae92a81d684f8e6477133f93cec4f4c837451f1b2bb75b48"
---

Consulta le voci della knowledge base di dominio e le confronta con il codice. Non modifica alcun file.

## Perché

Un modello capace legge già le voci e il codice e nota quando divergono. A cambiare da una risposta all'altra è
la forma: la voce viene citata senza la riga, e un confronto non dice quali voci concordano né che cosa è stato
letto. Questa skill fissa la forma, così che due confronti fatti a un mese di distanza si possano accostare.

## Casi d'uso

### Una domanda sul business

- **Contesto:** ti serve sapere che cosa significa una parola o quale regola si applica.
- **Azione:** chiedi.
- **Risultato:** la risposta, le voci da cui proviene e i punti in cui il codice fa qualcosa di diverso.

### La base è ancora vera

- **Contesto:** il codice è andato avanti da quando le voci sono state scritte.
- **Azione:** chiedi di confrontarli.
- **Risultato:** un report con le contraddizioni, ciò che nessun codice fa, le voci che concordano e ciò che è
  stato letto.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
What does "overdue" mean for a loan?
How many books can a member hold?
Is docs/domain still true?
```

## Ingressi e uscite

- **Ingressi**: le voci in `docs/domain/`, o nella cartella indicata da `domain_dir` in
  `.eng-skills/domain-kb-write.md`, il codice e i documenti più recenti del progetto.
- **Uscite**: una risposta o un report, restituiti in chat. Nessun file del progetto cambia.

## Requisiti

- Un modello di classe Sonnet o superiore.

## Limiti

- Non decide quale dei due abbia ragione: lo fa una persona del business.
- Confronta leggendo e non esegue nulla.
- Senza una base risponde a partire dai documenti e dal codice, e lo dichiara.
