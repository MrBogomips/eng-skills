---
title: "Skill ui-setup: controlli sull'interfaccia"
description: "Prepara un frontend React e TypeScript, passo dopo passo, perché colori a mano, componenti non approvati e stati mancanti facciano fallire un controllo."
source: "plugins/ui-skills/skills/ui-setup/README.md"
sourceHash: "sha256:a12b8fe3fe23bb55f2b7d053d6b9b09ed0cf4c38ffbcfe3811bc21b41440d863"
---

Installa i controlli che tengono coerente un'interfaccia, un passo alla volta, in un progetto nuovo o in uno che è già
andato alla deriva. Può anche descrivere un frontend esistente senza giudicarlo.

## Perché

Le regole scritte per le persone e per gli agenti di programmazione non impediscono a un'interfaccia di andare alla
deriva: la modifica successiva ne ignora una, e nulla fallisce. Questa skill mette ogni scelta in un file che uno
script legge. Ciò che è già nel codice viene contato e congelato, così nessuno deve correggerlo prima, e fallisce solo
una violazione nuova.

## Casi d'uso

### Fermare la deriva senza una bonifica

- **Contesto:** ogni modifica porta una nuova sfumatura dello stesso colore, o un altro pulsante.
- **Azione:** chiedi di preparare il progetto, solo il primo passo.
- **Risultato:** design token dietro le variabili che le schermate già usano, una baseline delle violazioni esistenti e
  un controllo che fallisce su una nuova, in locale e in CI.

### Verificare ogni stato di una schermata senza il backend

- **Contesto:** gli stati di caricamento, vuoto e di errore si vedono solo in produzione.
- **Azione:** chiedi il passo successivo.
- **Risultato:** Storybook con le violazioni di accessibilità trattate come errori, tipi generati dal contratto
  dell'API, dati simulati e un controllo che a ogni nuova schermata chiede la matrice dei suoi stati.

### Sapere che cosa c'è

- **Contesto:** si eredita un frontend.
- **Azione:** chiedi di descriverlo.
- **Risultato:** componenti, controlli HTML nativi, variabili e valori scritti a mano, con i conteggi e `path:line` (i
  primi otto punti di un valore ripetuto), e nessun giudizio.

## Come funziona

### I tre passi

| Passo | Che cosa fallisce da quel momento |
|---|---|
| 1. Token e lint | un valore grezzo o un token primitivo in uno stile, uno stile del kit sovrascritto da una pagina, un controllo HTML nativo dove il kit ne ha uno, una vista che importa il livello dati, un nuovo componente del kit che nessuno ha approvato |
| 2. Storybook e stati | un nuovo componente del kit senza contratto, una voce di contratto senza story, una schermata nuova o modificata senza matrice degli stati, una violazione di accessibilità in una story, tipi dell'API rimasti indietro rispetto al contratto, un codice di errore dell'API senza stato |
| 3. Riferimenti visivi | un componente del kit o una pagina chiave con un aspetto diverso, un flusso critico che si rompe |

Ogni passo funziona senza il successivo ed è una pull request a sé.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Every change makes this frontend less consistent: set it up so that this stops.
Go on with the next step of the interface setup.
Describe this frontend: components, values written by hand, use of the theme variables.
The plugin has a new version: update the check scripts.
```

## Configurazione

`.ui-skills/ui-setup.md`, nel suo front matter. Il file è committato con il progetto. Lo compila il setup:

| Impostazione | Nel template | Che cosa cambia |
|---|---|---|
| `stack` | React, TypeScript, Vite, Vitest | nulla negli script: dice a persone e agenti che cosa usa il progetto |
| `api_contract`, `api_types`, `api_types_command` | nessuno | il file OpenAPI, i tipi che ne derivano e il comando che li genera, che deve scrivere in `{out}`: senza, il controllo `api-types` riporta «non eseguito» |
| `api_error_schema` | nessuno | lo schema che elenca i codici di errore; senza, non vengono confrontati con gli stati |
| `api_errors_without_state` | nessuno | i codici di errore che nessuna schermata può incontrare |
| `api_simulation` | `fake-client` | `msw` per le schermate che chiamano l'API da sole |
| `decisions_dir` | nessuno | le decisioni registrate del progetto, che l'agente [`ui-reviewer`](/eng-skills/ui-skills/agents/ui-reviewer/) legge |
| `open_choices` | nessuno | le scelte che nessuno ha ancora confermato |

## Ingressi e uscite

- **File delle impostazioni**: `.ui-skills/ui-setup.md`, con lo stack, il contratto dell'API e le scelte ancora aperte.
  Il passo 1 crea anche, dai loro template, `.ui-skills/ui-check.md`, `.ui-skills/ui-tokens.md`,
  `.ui-skills/ui-kit.md`, `.ui-skills/ui-feature.md` e `.ui-skills/ui-prototype.md`. Una descrizione non ne crea
  nessuno.
- **Script**: una copia in `.ui-skills/scripts/`, da eseguire con `node .ui-skills/scripts/ui-check.mjs level fast`.
- **Design token**: la fonte in `tokens/` e i file compilati in `src/tokens/`.
- **Baseline**: `ui/violations/baseline.json`, le violazioni che c'erano, per file e regola.
- **File del progetto**: dipendenze e script in `package.json`, la configurazione degli strumenti e un paragrafo in
  `AGENTS.md`. Il passo 2 configura Storybook in `.storybook/` e scarica nel progetto le sue skill ufficiali. Il passo 3
  aggiunge i test end-to-end in `tests/e2e/` e il confronto delle immagini in `tests/visual/`. Di ogni passo si fa il commit su un branch a sé.
- **CI**: un workflow di GitHub Actions. Nel passo 3 un solo job può scrivere nel repository: invia le immagini
  candidate a un branch e apre una pull request, oppure ne stampa il link quando GitHub Actions non può crearne una. La
  prima volta i riferimenti non ci sono: il livello lento termina con «non eseguito», che la CI mostra come fallito,
  finché una persona non rivede le immagini proposte e ne fa il merge.
- **Decisioni**: proposte al registro del progetto; se non c'è, restano aperte nel file delle impostazioni.
- **Ricognizione**: un report sul terminale; non viene scritto nulla.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Node.js 22.12 o successivo; React con TypeScript. Le versioni che il plugin prova insieme sono in
  [assets/versions.json](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/assets/versions.json);
  Storybook è provato dalla 11.0.2 alla 11.1.0.

## Limiti

- Solo React con TypeScript. Con un altro framework fa la ricognizione e si ferma. I passi 2 e 3 richiedono Vite.
- I controlli leggono i valori solo nei file `.css`. Nel codice, ogni `style={{…}}` fuori da story e test è una
  violazione, qualunque sia il suo valore; un oggetto di stile passato per nome non viene visto. I valori in Sass, Less,
  classi utility o CSS in JavaScript non vengono controllati.
- I comandi e il workflow sono scritti per pnpm, e il workflow per GitHub Actions; con altri strumenti, adattali.
- Il passo 2 richiede Storybook 11: con una versione precedente il setup chiede prima di aggiornare, con una successiva
  si ferma.
- I tipi dell'API richiedono un contratto OpenAPI nel repository: senza, nulla si accorge di un'API cambiata.
- Le violazioni esistenti vengono congelate, non corrette, e contate per file e regola: sostituire un valore congelato
  con un altro nello stesso file passa.
- Gli errori del type checker e del linter non vengono congelati. Un controllo dei tipi che già fallisce resta fuori
  dal livello finché i suoi errori non sono corretti. Un linter installato dal setup parte senza le regole che il codice
  esistente viola; quello che il progetto ha già resta com'è.
- Le risposte simulate con `msw` non sono provate dalla CI del plugin.

## Skill correlate

- **Si affianca a**: [`ui-check`](/eng-skills/ui-skills/skills/ui-check/): esegue i controlli installati da questa
  skill e ne legge i report.
- **Si affianca a**: [`ui-tokens`](/eng-skills/ui-skills/skills/ui-tokens/): modifica i design token dopo il setup.
- **Si affianca a**: [`ui-kit`](/eng-skills/ui-skills/skills/ui-kit/): aggiunge o modifica un componente del kit dopo
  il setup.
- **Si affianca a**: [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/): costruisce le schermate, con i loro
  stati, dal passo 2 in poi.
- **Si affianca a**: [`ui-prototype`](/eng-skills/ui-skills/skills/ui-prototype/): non richiede alcun setup; i
  controlli installati tengono un prototipo grigio e separato.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): quando è installata, registra le scelte difficili da annullare.
