---
title: "Skill persistence-design: i dati salvati"
description: "Decide come un sistema salva i dati, registra database, mapping, clienti, report e garanzie e li rivede secondo regole fisse."
source: "plugins/eng-skills/skills/persistence-design/README.md"
sourceHash: "sha256:d3db19e2e71158c33f8830d71aa739104163903af3c461049e6d786f51676ed3"
---

Stabilisce come un sistema salva i suoi dati e tiene la risposta in un unico file: quale database e chi approva una
modifica del suo schema, come ci arriva il codice, che cosa garantisce che ogni promessa sia mantenuta, come restano
separati i dati di più clienti e dove leggono i report.

## Perché

Il design di nuove tabelle di solito è solido, e di solito è scritto in un documento nuovo con una struttura nuova. Chi
approva una migrazione, quali promesse il database non mantiene e che cosa dimostra che un cliente non legge mai le
righe di un altro tendono a restare fuori. Questa skill pone ogni volta le stesse domande, così la sessione successiva,
persona o agente, trova le risposte in un solo posto e due review si possono confrontare.

## Casi d'uso

### Accogliere altri clienti, o un report

- **Contesto:** un servizio costruito per un cliente deve servirne quaranta, e la sede centrale vuole cifre su cinque
  anni.
- **Azione:** chiedi di decidere come si salvano i dati.
- **Risultato:** lo storage scritto nella scheda, con le cifre dietro ogni scelta, un breve documento per le persone e
  l'elenco di ciò che il codice ancora non fa. Le migrazioni vengono scritte solo quando le chiedi.

### Rivedere prima che cresca

- **Contesto:** lo schema è stato fatto per poche righe e un solo cliente.
- **Azione:** chiedi di rivedere come sono salvati i dati.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e `path:line`. Non viene modificato nulla.

### Descrivere ciò che c'è

- **Contesto:** prendi in carico un sistema e vuoi conoscerne le tabelle e che cosa le protegge.
- **Azione:** chiedi come sono salvati i dati.
- **Risultato:** tabelle, chiavi, vincoli, lettori e promesse, ciascuno con il suo punto nel codice, senza giudizi.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Decide how we store the data of forty customers.
Should we use EF Core or Dapper here?
Review our database schema before the launch.
How does this service store its data?
```

## Configurazione

Il file delle impostazioni è `.eng-skills/persistence-design.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
del progetto. Lo crea il primo design, con lo storage così com'è nel codice; una review, una ricognizione o una domanda
non lo creano. Il file è committato con il progetto. Le sue chiavi stanno nel front matter YAML: database, migrazioni e
loro approvazione, accesso e mapping, `tenancy`, `promises`, `readers`, `growth`, `reports` e `totals`. Ciò che non è
ancora realizzato è segnato come `planned`, ciò che nessuno ha confermato è elencato in `proposed`.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/persistence-design.md`, la scheda dello storage, vedi
  [Configurazione](#configuration).
- **Guida**: un solo documento per le persone, quello del progetto se c'è, nel percorso indicato dalla chiave `guide`.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/persistence-design/references/rules.md) da `PER-D1` a `PER-D6`, da `PER-O1` a `PER-O3`, da `PER-T1` a
  `PER-T3`, `PER-R1`, `PER-R2` e `PER-K1`, e un blocco finale che uno script può leggere.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/persistence-design/references/survey.md) con `path:line` e senza rilievi.
- **Decisioni**: proposte al registro del progetto; se non c'è, i valori restano nel file delle impostazioni e le
  ragioni nella guida.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo per la registrazione facoltativa delle esecuzioni, solo libreria standard.

## Limiti

- Non c'è un controllo automatico: la review legge il codice e le migrazioni, non si collega a nessun database e non
  misura nulla.
- Provata su ASP.NET Core con EF Core e su Spring Boot con JPA e Flyway, entrambi su PostgreSQL. I database a documenti
  non sono stati provati.
- Decide il punto di arrivo, non i passi che ci portano un sistema in esercizio.
- I backup, per quanto tempo si conservano i dati, i permessi e l'ottimizzazione di una singola query non sono
  trattati.

## Skill correlate

- **Si affianca a**: [`safe-migration`](/eng-skills/skills/safe-migration/): i passi che portano un sistema in
  esercizio dal vecchio schema al nuovo; legge `readers` per trovare chi usa una tabella.
- **Si affianca a**: [`ddd-architect`](/eng-skills/skills/ddd-architect/): aggregati, repository e la versione di un
  aggregato.
- **Si affianca a**: [`integration-design`](/eng-skills/skills/integration-design/): i dati che partono verso un altro
  sistema, e se un altro lettore riceve una tabella, una vista o una copia.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): quando è installata, registra le scelte da cui è difficile
  tornare indietro.
- **Revisore**: [`project-reviewer`](/eng-skills/agents/project-reviewer/): rivede rispetto alle regole di questa skill
  in un contesto suo, in sola lettura.
