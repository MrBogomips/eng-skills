---
title: "Skill docs-impact: impatto sulla documentazione"
description: "Prima della consegna di un branch, indica quali sezioni della documentazione pubblica le sue modifiche rendono errate, incomplete o irraggiungibili."
source: "plugins/eng-skills/skills/docs-impact/README.md"
sourceHash: "sha256:99c066fff3120a5ff101d193570155b3152edf2f386889851bfd2d8820abde1f"
---

Verifica, prima della consegna di un branch, se le sue modifiche al codice toccano la documentazione
pubblica: README, guida utente, pagine di riferimento API o un sito GitHub Pages. Ottieni un report delle
sezioni che il branch rende errate, incomplete o irraggiungibili, di ciò che ciascuna richiede, dei nuovi
elementi pubblici che nessuna pagina documenta e un verdetto.

## Perché

Un branch cambia il codice mentre la documentazione continua a descriverlo com'era, e nessuno se ne accorge
finché un lettore non segue un flag rimosso. Questa skill scansiona l'intero corpus di documentazione
cercando ciò che il diff tocca, aggiunge gli impatti che nessun termine condiviso rivela e lascia la
correzione a un passo separato, così il report resta un controllo e non una riscrittura.

## Uso

Claude Code sceglie la skill prima della pull request finale di un branch, o quando lo chiedi:

```text
which documentation does this branch affect?
what docs does the range v1.4..HEAD make stale?
```

Non modifica mai la documentazione. Alla fine propone l'agente `documentation-writer` per fare le
modifiche, o l'agente `documentation-reviewer` per rivedere le pagine interessate.

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/docs-impact.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
  progetto. Non è necessario: per impostazione predefinita la skill controlla `README*`, `docs/**`, `doc/**` e i
  `*.md` di primo livello nel repository. Scrive il file quando le dai un'impostazione, o quando trova la forma
  precedente:

  ```yaml
  docs: [README.md, 'docs/**']
  source: https://github.com/example/payments-docs.git
  source_ref: main
  map:
    - {code: 'src/refunds/**', docs: docs/api/refunds.md}
  pages: off
  ```

  `docs` stabilisce i documenti da controllare; `source` indica una documentazione tenuta fuori dal repository, un
  percorso locale o un URL git; ogni voce di `map` lega il codice alle pagine che lo documentano; `pages: off`
  salta il rilevamento di GitHub Pages e il controllo della navigazione. Fino alla 0.14 erano righe di una sezione
  `## Documentation` del file di istruzioni: i loro valori vengono copiati nel file, e la sezione si può rimuovere
  quando esiste anche `.eng-skills/technical-writing.md`.
- **Report**: un file Markdown nella cartella temporanea della sessione, o nel percorso che indichi, con le
  sezioni interessate e una valutazione.

## Requisiti

Python 3 (solo libreria standard) e git 2.28 o successivo.

## Limiti

- Scansiona solo formati di documentazione (Markdown/MDX, reStructuredText, AsciiDoc, HTML) ed esclude i
  changelog; un file OpenAPI nel corpus di documentazione viene saltato.
- Il controllo della navigazione richiede una navigazione esplicita (un `nav:` di MkDocs o una sidebar di
  Docusaurus scritta a mano); non viene costruito alcun sito e non si segue alcun link.
- Un risultato vuoto copre termini condivisi e mappature, non il comportamento descritto solo in prosa: la
  skill legge il diff per quelli.
- Con una sorgente di documentazione esterna non vede le modifiche già fatte nel branch e salta il
  controllo della navigazione.
