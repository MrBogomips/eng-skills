---
title: "Installa e configura eng-skills"
description: "Come installare il plugin eng-skills e configurarlo per un progetto, secondo quanto descritto nel README del repository."
source: "README.md"
sourceHash: "sha256:a08009c3d6b77827b0879823247aa46da5dc0c4ec6b3c6c5b4a0e1cdf28eafa5"
---

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Se invece vuoi provare il plugin da un checkout, vedi [Sviluppo](https://github.com/MrBogomips/eng-skills#development).

## Configurazione del progetto

Le skill leggono una sezione facoltativa `## Documentation` nel file `CLAUDE.md` o `AGENTS.md` del progetto di destinazione:

```markdown
## Documentation
- Reference ID patterns: `FR-\d+`, `PROJ-\d+`
- Published as a whole: `docs/user/**`, `contracts/*.yaml`, `CHANGELOG.md`
- Document language: English
- Style guide: none
- Docs source: https://github.com/example/payments-docs.git@main
- Docs impact map: `src/refunds/**` => `docs/api/refunds.md`
- Docs pages: off
```

`Published as a whole` definisce anche l'insieme dei documenti che `docs-impact` controlla, ma questa skill analizza solo i formati di documentazione (Markdown/MDX, reStructuredText, AsciiDoc, HTML) ed esclude i changelog per impostazione predefinita. Nell'esempio qui sopra, quindi, ignora voci come `contracts/*.yaml` e `CHANGELOG.md`.

Le altre tre chiavi sono specifiche di `docs-impact`:

- `Docs source`: indica dove si trova la documentazione quando non è nel repository stesso; accetta un percorso locale o un URL git, con eventuale `@<ref>`.
- `Docs impact map`: associa un glob del codice alle pagine che lo documentano (`<code glob> => <doc glob>`); ripeti la chiave per ogni coppia.
- `Docs pages: off`: salta il rilevamento di GitHub Pages, gli URL e il controllo della navigazione.

Questa pagina riporta le sezioni di installazione e configurazione del [README](https://github.com/MrBogomips/eng-skills#readme) del repository.
