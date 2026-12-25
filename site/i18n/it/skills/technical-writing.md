---
title: "Skill technical-writing: testi tecnici chiari"
description: "Scrive, rivede e verifica testi tecnici per il pubblico di ciascuno: commenti doc, API, manuali, note di rilascio, senza far trapelare ID di progetto."
source: "plugins/eng-skills/skills/technical-writing/README.md"
sourceHash: "sha256:7a1875170c7ccb07779e62a448513b35a3bdbbdadc01ad1bc6c57671ae2cdf30"
---

Scrive, rivede, traduce e fa la review di testi tecnici per il lettore a cui arrivano: commenti doc, riferimenti
API, messaggi di errore, manuali, note di rilascio, runbook, commenti al codice e messaggi di lavoro.
Ottieni testi che seguono la ricetta del loro tipo di contenuto, tengono gli ID di requisiti e ticket fuori
da ciò che leggono gli utenti e li conservano dove servono a chi contribuisce.

## Perché

Il testo pubblicato lascia trapelare ciò che capiscono solo i collaboratori: un ID di requisito in una
docstring, un host interno in un file OpenAPI, una riscrittura che elimina un flag per essere più breve. La
fuga passa inosservata finché la documentazione non viene generata, e una richiesta semplice non la cerca.
Questa skill decide il pubblico di ogni testo da dove finisce, scrive il testo per gli utenti a partire dal
contratto, controlla ogni file toccato con uno scanner di fughe incluso e ogni riscrittura con un controllo
di fedeltà, e propone un diagramma quando un flusso o un ciclo di vita ne ha bisogno.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
document the public API of the refunds module
write the release notes for v2.3 from the merged PRs
rewrite this README section for new users, shorter
```

Per i documenti, la risposta termina con quattro righe: il diagramma disegnato o proposto, i fatti omessi
perché nessuna fonte li fornisce, la scansione delle fughe e il controllo di fedeltà, ciascuno con il suo
esito. Per un'email o un messaggio di chat, solo i fatti omessi.

## Ingressi e uscite

**File di tailoring**: `.eng-skills/technical-writing.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
progetto. La skill lo crea la prima volta che lavora sui documenti o sul codice di un progetto, da ciò che il
repository mostra; non per un'email, e mai durante una review:

```yaml
id_patterns: ['FR-\d+', 'PROJ-\d+']
published: ['docs/user/**', 'contracts/*.yaml', CHANGELOG.md]
language: English
code_language: English
register_it: tu in docs and UI; Lei in formal email    # only for documents in Italian
content_types:
  - {glob: 'docs/concepts/**', type: concept}
glossary: none
style_guide: none
```

Fino alla 0.14 queste impostazioni stavano in una sezione `## Documentation` del file di istruzioni. La skill ne copia i
valori nel file la prima volta che scrive e lascia la sezione com'è. `docs-impact` continua a leggervi le proprie righe
finché non ha anch'essa un file: rimuovi la sezione quando esistono sia `.eng-skills/technical-writing.md` sia
`.eng-skills/docs-impact.md`, o subito se non ha alcuna riga `Published as a whole`, `Docs source`,
`Docs impact map` o `Docs pages`.

Senza il file, le regole integrate dello scanner colgono comunque le forme comuni di ID, chiavi di tracker e host.

## Requisiti

Python 3 per lo scanner incluso e per il controllo di fedeltà (solo libreria standard); git per la
scansione delle modifiche di un branch.

## Limiti

- La scansione è igiene, non un confine di sicurezza: la cronologia di git e le source map portano ancora
  ciò che porta il sorgente.
- Non inventa mai un fatto mancante: lo chiede, o elenca la lacuna nella risposta.
