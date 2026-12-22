---
title: "Skill technical-writing: testi tecnici chiari"
description: "Scrive, rivede e controlla testi tecnici per il pubblico di ciascuno: commenti doc, API, manuali, note di rilascio, senza far trapelare ID di progetto."
source: "plugins/eng-skills/skills/technical-writing/README.md"
sourceHash: "sha256:68266c54bb019f293ef8575a0a0e03ab71f7463e4eb72d2362eea283a75d4b94"
---

Scrive, rivede, traduce e controlla testi tecnici per il lettore a cui arrivano: commenti doc, riferimenti
API, messaggi di errore, manuali, note di rilascio, runbook, commenti al codice e messaggi di lavoro.
Ottieni testi che seguono la ricetta del loro tipo di contenuto, tengono gli ID di requisiti e ticket fuori
da ciò che leggono gli utenti e li conservano dove servono a chi contribuisce.

## Perché

Il testo pubblicato lascia trapelare ciò che capiscono solo i collaboratori: un ID di requisito in una
docstring, un host interno in un file OpenAPI, una riscrittura che elimina un flag per essere più breve. La
fuga passa inosservata finché la documentazione non viene generata, e una richiesta semplice non la cerca.
Questo skill decide il pubblico di ogni testo da dove finisce, scrive il testo per gli utenti a partire dal
contratto, controlla ogni file toccato con uno scanner di fughe incluso e ogni riscrittura con un controllo
di fedeltà, e propone un diagramma quando un flusso o un ciclo di vita ne ha bisogno.

## Uso

Chiedi con parole tue; Claude Code sceglie lo skill:

```text
document the public API of the refunds module
write the release notes for v2.3 from the merged PRs
rewrite this README section for new users, shorter
```

Per i documenti, la risposta termina con quattro righe: il diagramma disegnato o proposto, i fatti omessi
perché nessuna fonte li fornisce, la scansione delle fughe e il controllo di fedeltà, ciascuno con il suo
esito. Per un'email o un messaggio di chat, solo i fatti omessi.

## Ingressi e uscite

Lo skill legge una sezione facoltativa `## Documentation` nel `CLAUDE.md` o `AGENTS.md` del progetto, e te
la propone una volta se manca:

```markdown
## Documentation
- Reference ID patterns: `FR-\d+`, `PROJ-\d+`
- Published as a whole: `docs/user/**`, `contracts/*.yaml`, `CHANGELOG.md`
- Document language: English (code identifiers: English)
- Register (IT): tu in docs and UI; Lei in formal email
- Content types: `docs/concepts/**` → concept, `docs/guides/**` → how-to
- Glossary: none
- Style guide: none
```

`Register (IT)` vale solo per i documenti in italiano. Anche `docs-impact` legge `Published as a whole`.

Senza questa sezione, le regole integrate dello scanner colgono comunque le forme comuni di ID, chiavi di
tracker e host.

## Requisiti

Python 3 per lo scanner incluso e per il controllo di fedeltà (solo libreria standard); git per la
scansione delle modifiche di un branch.

## Limiti

- La scansione è igiene, non un confine di sicurezza: la cronologia di git e le source map portano ancora
  ciò che porta il sorgente.
- Non inventa mai un fatto mancante: lo chiede, o elenca la lacuna nella risposta.
