---
title: "Skill domain-kb-read: interrogare il dominio"
description: "Risponde alle domande sul business a partire dalla knowledge base di dominio e dice dove la base e il codice si contraddicono."
source: "plugins/eng-skills/skills/domain-kb-read/README.md"
sourceHash: "sha256:0ed034122a24778a48121a1044fe0c89ea691c4b19788998b55c86c7000ddefc"
---

Consulta le voci della knowledge base di dominio e le mette a confronto con il codice. Non modifica nessun file.

## Perché

Un modello capace legge già le voci e il codice e nota quando divergono. A cambiare da una risposta all'altra è
la forma: la voce viene citata senza la riga, e un confronto non dice quali voci concordano né che cosa è stato
letto. Questa skill fissa la forma, così che due confronti fatti a un mese di distanza si possano accostare.

## Casi d'uso

### Una domanda sul business

- **Contesto:** ti serve sapere che cosa significa una parola o quale regola si applica.
- **Azione:** chiedi.
- **Risultato:** la risposta, le voci da cui proviene e i punti in cui il codice fa qualcos'altro.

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

- **Ingressi**: le voci in `docs/domain/`, o nella cartella che `domain_dir` indica in
  `.eng-skills/domain-kb-write.md` (o nel file indicato dall'`AGENTS.md` / `CLAUDE.md` del progetto), il codice e i
  documenti più recenti del progetto. Questa skill non ha un file delle impostazioni suo, e non crea
  quello di `domain-kb-write`.
- **Uscite**: una risposta o un report, direttamente nella conversazione. Nessun file del progetto cambia.

## Requisiti

- Un modello di classe Sonnet o superiore.

## Limiti

- Non decide quale dei due abbia ragione: lo decide una persona del business.
- Confronta leggendo, e non esegue nulla.
- Senza una base risponde a partire dai documenti e dal codice, e lo dice.

## Skill correlate

- **Prima di questa**: [`domain-kb-write`](/eng-skills/skills/domain-kb-write/): avvia la base, e corregge una voce
  che questa skill trova sbagliata.
- **Alternativa**: [`ddd-architect`](/eng-skills/skills/ddd-architect/): quando c'è da rivedere un modello di dominio.
