---
title: "Skill api-design: contratti OpenAPI"
description: "Tiene il contratto OpenAPI e gli esempi dei messaggi di un servizio REST come file controllati in CI, e ne fa review e ricognizione con report fissi."
source: "plugins/eng-skills/skills/api-design/README.md"
sourceHash: "sha256:5a47abe9dc680892ca2a389a6059e00eb79b9b3f707cda90f9c99581775ef1af"
---

Tiene il contratto di un servizio REST in un unico file OpenAPI versionato, generato dal codice, e lo
protegge in CI: il file corrisponde al codice, una breaking change richiede una nuova versione e ogni corpo di
errore segue un solo formato con codici elencati. Anche i messaggi che il servizio invia a un broker hanno un
contratto: esempi contro cui vengono testate entrambe le parti e che, una volta pubblicati, non cambiano più.
Rivede un'API secondo regole a gravità fisse e fa la ricognizione di una esistente senza giudicarla.

## Perché

Senza la skill, un modello capace imposta bene il contratto e i suoi controlli in CI, ma lascia i corpi di
errore in più forme, fa fallire una breaking change anche quando la versione cambia e dà per buono un
confronto che non ha potuto girare. Se gli chiedi di rivedere un'API, trova i problemi reali, ma ogni review ha
sezioni e scala proprie, senza ID di regola e senza un elenco che uno script possa leggere, così due review non
si possono confrontare. Se gli chiedi che cosa espone un'API, risponde senza `path:line`, senza il commit che ha
letto e senza dire che cosa non ha letto. La skill fissa queste scelte e affida review e ricognizioni a un agente
che legge il codice in un contesto proprio.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
set up an API contract for this service, and make CI fail when a change breaks clients
review the API of this service before we release it
put the messages between these two services under a contract
what operations does this API expose, and how are errors and versioning handled?
```

Al primo uso crea il file di tailoring del progetto e propone una riga per l'`AGENTS.md`. Review e ricognizioni
girano nell'agente `api-reviewer`, indipendente da chi ha scritto il codice.

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/api-design.md`: percorso del contratto, comando di rigenerazione, branch
  di integrazione, politica di versione, formato degli errori, paginazione, idempotenza. Lo leggono anche i
  controlli; le deroghe stanno negli ADR. I valori sono le chiavi del suo front matter YAML; un file di una
  versione precedente viene riscritto in questa forma, con tutti i valori, da `api_contract.py migrate`, e la copia
  dello script nel progetto viene sostituita con quella nuova.
- **Controlli**, eseguiti nella CI del progetto da una sua copia di `api_contract.py`: `contract-drift`,
  `contract-compat`, `error-format` e `message-contract`. Ognuno esce con 0 se passa, 1 se fallisce, 2 se non è
  stato eseguito. Girano su ogni pull request le cui modifiche possono toccare il contratto, e su ogni push sul
  branch di integrazione.
- **Report di review**: rilievi con gravità, ID della regola, `path:line` e correzione, esiti dei controlli,
  mentoring, punti di forza, deroghe, decisioni necessarie, copertura e un blocco YAML dei rilievi.
- **Esempi di messaggi**: un file JSON per ogni forma di ogni messaggio, in `messages_path`. Una nuova forma è un
  nuovo file; quello vecchio viene rimosso, e nominato in `messages_retired`, quando più nulla invia o conserva
  quella forma.
- **Report di ricognizione**: una riga per ogni operazione che il codice espone e per ogni messaggio che invia,
  ogni modo in cui costruisce un corpo di errore, nessun rilievo.
- **File di riferimento dei pattern**: uno per ogni pattern adottato in `pattern_refs`, con il riferimento nel
  codice e il suo commit.
- **ADR**: decisioni e deroghe, offerte come proposte alla skill `adr`.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Nel progetto: Python 3.10 o successivo per i controlli, e `oasdiff` per `contract-compat`, fissato dal
  progetto nella sua CI.
- Le forme dei pattern sono date per ASP.NET Core su .NET 10; altri stack seguono i contratti dei pattern.

## Limiti

- Solo contratti generati dal codice: un contratto scritto a mano, rispetto al quale si controlla il codice,
  non è ancora supportato, e con esso la skill applica le regole leggendo e non esegue alcun controllo.
- Imposta, controlla e rivede il contratto; progettare o modificare singoli endpoint non è ancora coperto.
- Solo REST con OpenAPI, in JSON: niente contratti YAML, gRPC o GraphQL.
- Messaggi solo in JSON, per esempi: niente schema registry, Avro o Protobuf. Il controllo confronta file; che il
  codice li produca e li legga lo dimostrano i test del progetto.
- Stabilire quali parti si scambiano messaggi, e con quali garanzie, spetta a
  [`integration-design`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/integration-design/README.md).
- Non è per gateway e prodotti API, per la progettazione del livello applicativo (`clean-architecture`) né per
  la prosa di riferimento delle API (`technical-writing`).
- Review e ricognizioni non cambiano nulla nel progetto; il controllo di drift ricostruisce il contratto e lo
  rimette a posto.
- Il controllo di drift presuppone che la build scriva gli stessi byte per lo stesso codice; la skill lo
  verifica durante l'impostazione.
