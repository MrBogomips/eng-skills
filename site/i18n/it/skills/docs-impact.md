---
title: "Skill docs-impact: impatto sulla documentazione"
description: "Prima della consegna di un branch, indica quali sezioni della documentazione pubblica le sue modifiche rendono errate, incomplete o irraggiungibili."
source: "plugins/eng-skills/skills/docs-impact/README.md"
sourceHash: "sha256:9a71216366c05ddd6cbe5035c7395994a1e50e881f23593195253fcc0cbc2555"
---

Controlla, prima che un branch venga consegnato, se le sue modifiche al codice toccano la documentazione
pubblica: README, guida utente, pagine di riferimento delle API o un sito GitHub Pages. Ottieni un report con le
sezioni che il branch rende errate, incomplete o irraggiungibili, ciò che serve a ciascuna, i nuovi elementi
pubblici che nessuna pagina documenta, e un verdetto.

## Perché

Un branch cambia il codice mentre la documentazione continua a descriverlo com'era, e nessuno se ne accorge
finché un lettore non prova a usare un flag che è stato rimosso. Questa skill cerca in tutta la documentazione ciò che il
diff tocca, aggiunge gli impatti che nessun termine in comune rivela e lascia la correzione a un passo separato,
così il report resta un controllo e non diventa una riscrittura.

## Casi d'uso

### Prima della pull request

- **Contesto:** un branch rinomina un flag, e la guida utente mostra ancora quello vecchio.
- **Azione:** chiedi su quale documentazione incide il branch, o lascia che la skill parta prima della pull request
  finale.
- **Risultato:** un report con le sezioni da cambiare, ciascuna con ciò che le serve, e un verdetto. Nessuna pagina
  viene modificata.

### Prima di un rilascio

- **Contesto:** dall'ultimo rilascio sono stati fatti molti merge di branch.
- **Azione:** chiedi quale documentazione è superata dopo le modifiche fatte dall'ultimo tag in poi.
- **Risultato:** lo stesso report su tutto l'intervallo, con i nuovi elementi pubblici che nessuna pagina documenta.

## Uso

Claude Code sceglie la skill prima della pull request finale di un branch, o quando lo chiedi:

```text
which documentation does this branch affect?
what docs does the range v1.4..HEAD make stale?
```

Non modifica mai la documentazione. Alla fine propone l'agente `documentation-writer` per fare le
modifiche, o l'agente `documentation-reviewer` per rivedere le pagine interessate.

## Configurazione

Il file delle impostazioni è `.eng-skills/docs-impact.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
progetto. Non è necessario: per impostazione predefinita la skill controlla `README*`, `docs/**`, `doc/**` e i `*.md`
di primo livello del repository. Crea il file quando le dai un'impostazione, quando i valori predefiniti non vanno bene
per il progetto o quando trova la forma precedente:

```yaml
docs: [README.md, 'docs/**']
source: https://github.com/example/payments-docs.git
source_ref: main
map:
  - {code: 'src/refunds/**', docs: docs/api/refunds.md}
pages: off
```

`docs` stabilisce i documenti da controllare; `source` indica una documentazione tenuta fuori dal repository, un
percorso locale o un URL git; ogni voce di `map` lega il codice alle pagine che lo documentano; `pages: off` salta
il rilevamento di GitHub Pages e il controllo della navigazione. [Tutte le chiavi in dettaglio](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/docs-impact/references/configuration.md).
Il file è committato con il progetto.

Fino alla 0.14 erano righe di una sezione `## Documentation` del file di istruzioni: i loro valori vengono copiati
nel file, e la sezione si può togliere quando esiste anche `.eng-skills/technical-writing.md`.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/docs-impact.md`, facoltativo, vedi [Configurazione](#configuration).
- **Report**: un file Markdown nella cartella temporanea della sessione, o nel percorso che indichi, con le
  sezioni interessate e una valutazione.

## Requisiti

Python 3.9 o successivo (solo libreria standard) e git 2.28 o successivo.

## Limiti

- Esamina solo i formati di documentazione (Markdown/MDX, reStructuredText, AsciiDoc, HTML) ed esclude i
  changelog; un file OpenAPI che sta nella documentazione viene saltato.
- Il controllo della navigazione richiede una navigazione esplicita (un `nav:` di MkDocs o una sidebar di
  Docusaurus scritta a mano); non viene costruito nessun sito e non viene seguito nessun link.
- Un risultato vuoto copre i termini in comune e le mappature, non il comportamento descritto solo in prosa: per
  quello la skill legge il diff.
- Con una documentazione che sta fuori dal repository non vede le modifiche già fatte nel branch, e salta il
  controllo della navigazione.

## Skill correlate

- **Si affianca a**: [`technical-writing`](/eng-skills/skills/technical-writing/): scrive e rivede la documentazione.
- **Si affianca a**: [`documentation-writer`](/eng-skills/agents/documentation-writer/): fa le modifiche, quando
  accetti la proposta.
- **Revisore**: [`documentation-reviewer`](/eng-skills/agents/documentation-reviewer/): rivede le pagine interessate,
  quando accetti la proposta.
