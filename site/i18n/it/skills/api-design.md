---
title: "Skill api-design: contratti OpenAPI"
description: "Tiene il contratto OpenAPI e gli esempi dei messaggi di un servizio REST come file controllati in CI, e ne fa review e ricognizione con report fissi."
source: "plugins/eng-skills/skills/api-design/README.md"
sourceHash: "sha256:31c9624cbcd0104e6f05adff655c76c9bd4c68d6c3e638aa76c92ab184eceeac"
---

Tiene il contratto di un servizio REST in un unico file OpenAPI committato, generato dal codice, e lo protegge in CI:
il file corrisponde al codice, una breaking change richiede una nuova versione e ogni corpo di errore segue un solo
formato con codici elencati. Anche i messaggi che il servizio invia a un broker hanno un contratto: esempi contro cui
vengono testate entrambe le parti e che, una volta pubblicati, non cambiano più. Rivede un'API rispetto a regole con
gravità fisse, e fa la ricognizione di una esistente senza giudicarla.

## Perché

Senza la skill, un modello capace imposta bene il contratto e i suoi controlli in CI, ma lascia i corpi di errore in
più forme, fa fallire una breaking change anche quando la versione cambia e fa passare un confronto che non ha potuto
essere eseguito. Se gli chiedi di rivedere un'API, trova i problemi reali, ma ogni review ha sezioni e scala proprie,
senza ID di regola e senza un elenco che uno script possa leggere, così due review non si possono confrontare. Se gli
chiedi che cosa espone un'API, risponde senza `path:line`, senza il commit che ha letto e senza dire che cosa non ha
letto. La skill fissa queste scelte e affida review e ricognizioni a un agente che legge il codice in un contesto suo.

## Casi d'uso

### Fermare le modifiche che rompono i client

- **Contesto:** un servizio ha dei client, e niente confronta la sua API con ciò che loro si aspettano.
- **Azione:** chiedi di impostare il contratto e i suoi controlli.
- **Risultato:** il contratto generato dal codice e committato, i controlli in CI, e i corpi di errore fuori
  dall'unico formato elencati con una proposta di migrazione.

### Rivedere prima di un rilascio

- **Contesto:** una versione del servizio sta per uscire.
- **Azione:** chiedi di rivedere la sua API.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e l'esito di ogni controllo, e le decisioni
  da prendere. Nel progetto non viene cambiato niente.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
set up an API contract for this service, and make CI fail when a change breaks clients
review the API of this service before we release it
put the messages between these two services under a contract
what operations does this API expose, and how are errors and versioning handled?
```

Review e ricognizioni sono eseguite nell'agente `api-reviewer`, indipendente da chi ha scritto il codice.

## Configurazione

Il file delle impostazioni è `.eng-skills/api-design.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
progetto: percorso del contratto, comando di rigenerazione, branch di integrazione, politica di versione, formato degli
errori, paginazione, idempotenza. Lo leggono anche i controlli; le eccezioni stanno negli ADR. Un setup lo crea e
propone una riga per `AGENTS.md`. Una review o una ricognizione no: lavorano su una bozza fuori dal progetto e la
propongono alla fine. Il file è committato con il progetto.

I valori sono le chiavi del suo front matter YAML. In un setup, un file di una versione precedente viene riscritto in
questa forma, con tutti i valori conservati, da `api_contract.py migrate`, e la copia dello script nel progetto viene
sostituita con quella nuova. Una review o una ricognizione si limitano a proporlo.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/api-design.md`, vedi [Configurazione](#configuration).
- **Contratto**: `contract/openapi.json` nel template del file delle impostazioni, scritto dalla build del progetto e
  committato.
- **Controlli**, eseguiti nella CI del progetto dalla sua copia dello script, per impostazione predefinita
  `.eng-skills/api-design/api_contract.py`: `contract-drift`, `contract-compat`, `error-format` e `message-contract`.
  Ognuno esce con 0 (superato), 1 (fallito) o 2 (non eseguito). Sono eseguiti su ogni pull request le cui modifiche
  possono arrivare al contratto, e a ogni push sul branch di integrazione.
- **Report di review**: rilievi con gravità, ID della regola, `path:line` e correzione, esiti dei controlli,
  mentoring, punti di forza, eccezioni, decisioni da prendere, copertura e un blocco YAML dei rilievi.
- **Esempi di messaggi**: un file JSON per ogni forma di ogni messaggio, in `messages_path` (`contract/messages` nel
  template), committato. Una nuova forma è un nuovo file; quello vecchio viene rimosso, e nominato in
  `messages_retired`, quando più niente lo invia o lo conserva.
- **Report di ricognizione**: una riga per ogni operazione che il codice espone e per ogni messaggio che invia, ogni
  modo in cui costruisce un corpo di errore, nessun rilievo.
- **Riferimenti dei pattern**: un file per ogni pattern adottato in `pattern_refs`, `docs/patterns` per impostazione
  predefinita, con il riferimento al codice e il suo commit.
- **ADR**: decisioni ed eccezioni, offerte come proposte alla skill `adr`.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Nel progetto: Python 3.10 o successivo per i controlli, e `oasdiff` per `contract-compat`, fissato dal progetto
  nella sua CI.
- Le forme dei pattern sono date per ASP.NET Core su .NET 10; gli altri stack seguono i contratti dei pattern.

## Limiti

- Solo contratti generati dal codice: un contratto scritto a mano, rispetto al quale si controlla il codice, non è
  ancora supportato. In quel caso la skill applica le regole leggendo e non esegue nessuno dei tre controlli del
  contratto HTTP; `message-contract` non ne risente.
- Imposta, controlla e rivede il contratto; progettare o modificare singoli endpoint non è ancora coperto.
- Solo REST con OpenAPI, in JSON: niente contratti YAML, gRPC o GraphQL.
- Messaggi solo in JSON, per esempi: niente schema registry, Avro o Protobuf. Il controllo confronta file; che il
  codice li produca e li legga lo dimostrano i test del progetto.
- Stabilire quali parti si scambiano messaggi, e con quali garanzie, spetta a
  [`integration-design`](/eng-skills/skills/integration-design/).
- Non è per i gateway e i prodotti API, per la progettazione del livello applicativo o per la prosa di un riferimento
  delle API.
- Review e ricognizioni non cambiano niente nel progetto; il controllo di drift ricostruisce il contratto e poi
  ripristina il file com'era.
- Il controllo di drift presuppone che la build scriva gli stessi byte per lo stesso codice; la skill lo verifica al
  setup.

## Skill correlate

- **Si affianca a**: [`integration-design`](/eng-skills/skills/integration-design/): decide quali parti si scambiano messaggi e con
  quali garanzie, e lascia i loro campi a questa skill.
- **Si affianca a**: [`safe-migration`](/eng-skills/skills/safe-migration/): pianifica quando una forma vecchia se ne va; i controlli
  di questa skill dicono se una modifica rompe i client.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra le decisioni e le eccezioni.
- **Alternativa**: [`clean-architecture`](/eng-skills/skills/clean-architecture/): per il livello applicativo dietro
  l'API.
- **Alternativa**: [`technical-writing`](/eng-skills/skills/technical-writing/): per la prosa di un riferimento delle API.
- **Revisore**: [`api-reviewer`](/eng-skills/agents/api-reviewer/): fa la review o la ricognizione dell'API, in sola lettura.
