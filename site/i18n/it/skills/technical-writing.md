---
title: "Skill technical-writing: testi tecnici chiari"
description: "Scrive, rivede e verifica testi tecnici per il pubblico di ciascuno: commenti doc, API, manuali, note di rilascio, senza far trapelare ID di progetto."
source: "plugins/eng-skills/skills/technical-writing/README.md"
sourceHash: "sha256:e24bcb15c47234d245b149005a30198c9018ff2fef4cb2650330025a479253a2"
---

Scrive, rivede, traduce e fa la review di testi tecnici per il lettore a cui arrivano: commenti doc, riferimenti API,
messaggi di errore, manuali, note di rilascio, runbook, commenti al codice e messaggi di lavoro. Ottieni testi che
seguono la ricetta del loro tipo di contenuto, tengono gli ID di requisiti e ticket fuori da ciò che leggono gli utenti
e li conservano dove servono a chi contribuisce.

## Perché

Il testo pubblicato lascia trapelare ciò che capisce solo chi contribuisce: un ID di requisito in una docstring, un
host interno in un file OpenAPI, una riscrittura che elimina un flag per essere più breve. La fuga passa inosservata
finché la documentazione non viene generata, e una semplice richiesta non la cerca. Questa skill decide il pubblico di
ogni testo da dove va a finire, scrive il testo per gli utenti a partire dal contratto, controlla ogni file toccato con
lo scanner di fughe che porta con sé e ogni riscrittura con un controllo di fedeltà, e propone un diagramma quando un
flusso o un ciclo di vita ne ha bisogno.

## Casi d'uso

### Documentare una API pubblica

- **Contesto:** un modulo ha ID di requisito nelle sue specifiche, e i suoi commenti doc vengono pubblicati.
- **Azione:** chiedi di documentare la sua API pubblica.
- **Risultato:** commenti doc che dicono che cosa fa ogni elemento, i suoi ingressi, i suoi errori e le sue garanzie,
  senza ID di progetto. Gli ID vanno nei commenti di implementazione, e ciò che nessuna fonte dice è elencato come
  lacuna.

### Riscrivere una pagina senza perdere fatti

- **Contesto:** una sezione del README è troppo lunga per i nuovi utenti.
- **Azione:** chiedi una versione più breve.
- **Risultato:** gli stessi comandi, flag, valori predefiniti e avvertenze in meno prosa, confrontati con l'originale
  dal controllo di fedeltà. Ogni differenza è corretta o giustificata nella risposta.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
document the public API of the refunds module
write the release notes for v2.3 from the merged PRs
rewrite this README section for new users, shorter
```

Per i documenti, la risposta termina con quattro righe: il diagramma disegnato o proposto, i fatti lasciati fuori perché
nessuna fonte li dà, la scansione delle fughe e il controllo di fedeltà, ciascuno con il suo esito. Per un'email o un
messaggio di chat, solo i fatti lasciati fuori.

## Configurazione

Il file delle impostazioni è `.eng-skills/technical-writing.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
del progetto. La skill lo crea la prima volta che lavora sui documenti o sul codice di un progetto, da ciò che il
repository mostra; non lo crea per un'email o un messaggio di chat, né in una review, né quando vieti altri file: in
quel caso lo propone. Il file è committato con il progetto. Le sue chiavi stanno nel front matter YAML, qui con valori
di esempio:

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

Fino alla 0.14 queste impostazioni stavano in una sezione `## Documentation` del file di istruzioni. La skill ne copia
i valori nel file la prima volta che scrive e lascia la sezione com'è. `docs-impact` continua a leggervi le sue righe
finché non ha un file anche lei: rimuovi la sezione quando esistono sia `.eng-skills/technical-writing.md` sia
`.eng-skills/docs-impact.md`, o subito quando non ha nessuna riga `Published as a whole`, `Docs source`,
`Docs impact map` o `Docs pages`.

Senza il file, le regole integrate dello scanner colgono comunque le forme comuni di ID, chiavi di tracker e host.

## Ingressi e uscite

- **Ingressi**: il testo o il codice da documentare, e le sue fonti: specifiche, note di design, commit.
- **Testi**: scritti o modificati dove il progetto li tiene. Una review non ne modifica nessuno.
- **File delle impostazioni**: `.eng-skills/technical-writing.md`, vedi [Configurazione](#configuration).
- **Diagramma**: disegnato quando è disponibile una skill o uno strumento che produce il suo tipo; altrimenti il suo
  brief, nella risposta.

## Requisiti

Python 3.9 o successivo per lo scanner e il controllo di fedeltà inclusi (solo libreria standard); git per la scansione
delle modifiche di un branch.

## Limiti

- La scansione è igiene, non un confine di sicurezza: la cronologia di git e le source map portano ancora ciò che porta
  il sorgente.
- Non inventa mai un fatto mancante: lo chiede, o elenca la lacuna nella risposta.

## Skill correlate

- **Prima di questa**: [`docs-impact`](/eng-skills/skills/docs-impact/): trova le sezioni toccate dalle modifiche di un
  branch, e propone i due agenti qui sotto.
- **Si affianca a**: [`api-design`](/eng-skills/skills/api-design/): imposta e controlla il contratto dell'API; la
  prosa di un riferimento API spetta a questa skill.
- **Si affianca a**: [`codebase-conventions`](/eng-skills/skills/codebase-conventions/): lascia a questa skill le regole
  sui commenti.
- **Si affianca a**: [`incident-readiness`](/eng-skills/ops-skills/skills/incident-readiness/), di `ops-skills`: prende
  da questa skill, quando è installata, il modo di scrivere i runbook e le analisi degli incidenti.
- **Si affianca a**: [`documentation-writer`](/eng-skills/agents/documentation-writer/): segue questa skill per fare, in
  un contesto suo, un passaggio sulla documentazione entro un perimetro dato.
- **Revisore**: [`documentation-reviewer`](/eng-skills/agents/documentation-reviewer/): controlla rispetto a questa
  skill, in un contesto suo, il testo scritto o modificato, e non modifica nulla.
