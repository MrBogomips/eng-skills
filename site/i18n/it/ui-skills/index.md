---
title: "ui-skills: che cosa fa e come si installa"
description: "Un plugin per Claude Code che tiene coerente un frontend React e TypeScript: design token, kit di componenti, schermate con i loro stati e controlli."
source: "plugins/ui-skills/README.md"
sourceHash: "sha256:1ee3e54688b241dd3c27574eb59f701606be4533096f12330e5027276b230a16"
---

Un plugin per Claude Code che tiene coerente un frontend in React e TypeScript mentre lo modificano agenti di
programmazione e persone: design token, un kit di componenti, schermate con i loro stati, mockup e prototipi usa e
getta, e i controlli che li tengono insieme, che in CI vengono eseguiti senza il plugin.

## Perché

Un agente di programmazione, se glielo chiedi, costruisce una buona schermata. La decima ha un pulsante suo, un verde
suo e nessuno stato di errore, perché quando le indicazioni sono state ignorate non è fallito nulla. Queste skill
scrivono ogni scelta in un file che uno script legge, congelano ciò che c'è già e fanno fallire la violazione
successiva. I componenti e gli stati di una schermata li approva comunque una persona.

## Casi d'uso

### Fermare la deriva di un'interfaccia

**Contesto:** Hai un frontend che funziona, dove ogni pagina porta un'altra sfumatura dello stesso colore.

**Azione:** Chiedi di prepararlo, solo il primo passo.

**Risultato:** Le violazioni che hai vengono congelate in un file, e una nuova fa fallire il controllo.

### Costruire una schermata con tutti gli stati

**Contesto:** Il setup è al secondo passo. Ti serve una pagina che carica dati, e di solito gli stati vuoto e di errore
si vedono in produzione.

**Azione:** Chiedi la pagina.

**Risultato:** Una matrice dei suoi stati che una persona deve approvare, poi la pagina con una story testata per
ciascuno.

### Scegliere fra due flussi

**Contesto:** Nessuno è d'accordo sull'ordine dei passi.

**Azione:** Chiedi qualcosa che le persone possano provare cliccando.

**Risultato:** Una pagina grigia che si apre con un doppio clic, e una scheda che dice chi decide.

## Come funziona

### Da una domanda aperta a una schermata controllata

Una schermata nuova parte dal passo 3. I primi due passi la precedono solo quando c'è qualcosa da decidere. Una modifica
al solo kit parte dal 3a.

```mermaid
flowchart LR
  accTitle: Da una domanda aperta a una schermata controllata
  accDescr: Un prototipo decide i passi di un flusso e un mockup decide l'aspetto, quando l'uno o l'altro è aperto. La schermata si costruisce quando chi la approva ha approvato la sua matrice degli stati, e i componenti nuovi sono approvati a parte. I controlli vengono eseguiti prima che la modifica sia chiusa e in CI.
  p[1. prototipo] --> m[2. mockup]
  m -->|il tuo sì| s[3. schermata]
  k[3a. componente] -->|approvato| s
  s --> c[4. controllo]
%% ink1: s
%% ink2: k
%% ink3: p m
```

| Passo | Quando | Chi approva |
|---|---|---|
| 1. Prototipo, con [`ui-prototype`](/eng-skills/ui-skills/skills/ui-prototype/) | i passi di un flusso nuovo non sono decisi | quale versione ha vinto lo decide la persona o il ruolo indicato nella scheda del prototipo |
| 2. Mockup, con [`ui-mockup`](/eng-skills/ui-skills/skills/ui-mockup/) | l'aspetto della schermata va concordato prima di scrivere codice | tu, con un sì nella conversazione |
| 3. Schermata, con [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/) | si costruisce o si modifica una schermata | chi approva le schermate, sulla matrice degli stati (una riga per ogni stato che gli utenti possono vedere), prima del codice |
| 3a. Componente, con [`ui-kit`](/eng-skills/ui-skills/skills/ui-kit/) | al kit serve un componente nuovo o una modifica a uno che c'è | chi approva il kit, sulla proposta, prima del codice |
| 4. Controllo, con [`ui-check`](/eng-skills/ui-skills/skills/ui-check/) | prima che una modifica sia chiusa, poi in CI | nessuno per i controlli; una persona rivede le nuove immagini di riferimento e ne fa il merge |

`ui-feature` scrive l'esito del prototipo nella matrice degli stati, le cui righe partono anche dal mockup approvato.
Quando la matrice è approvata, elimina la cartella del prototipo nella stessa modifica che costruisce la prima
schermata. A un prototipo e a un mockup non serve alcun setup; la matrice arriva con il passo 2 del
[setup](/eng-skills/ui-skills/skills/ui-setup/), e le immagini di riferimento con il suo passo 3.

### Che cosa vale come approvazione

| Che cosa | Come si approva | Che cosa la riapre |
|---|---|---|
| Mockup | Dici di sì nella conversazione, e la skill scrive chi e quando in `mockup/states.md`. Il silenzio, o una richiesta di costruire, non è un sì | qualunque modifica al mockup |
| Componente nuovo, o modifica al suo contratto | Chi approva compila `approved_by` e `approved_on` in `ui/proposals/<component>.md` | una modifica al contratto |
| Stati di una schermata | Chi approva compila gli stessi due campi in `ui/features/<screen>/states.md` | una modifica a uno stato |

Per un componente e per gli stati un sì in chat non basta, e le skill non compilano mai i due campi. L'approvazione di
un mockup non approva gli stati.

Chi approva è scritto nelle impostazioni `kit_approver` e `feature_approver`. I loro valori iniziali, `interface-owner`
e `frontend-owner`, sono solo nomi di ruolo: chi risponde del kit e chi risponde delle schermate. Il setup chiede chi
approva quando dal repository non si capisce, e in quelle impostazioni puoi scrivere un nome. Nessuno script legge le
due impostazioni: i controlli vedono che i campi sono compilati, non chi li ha compilati.

### Che cosa una modifica non può fare

Una modifica a una schermata non può far diventare verdi i propri controlli. Se tocca anche i controlli, la loro
configurazione, le violazioni congelate o le immagini di riferimento, fallisce, e le immagini di riferimento si
producono solo in CI, in una pull request a sé. Il costo è una pull request in più quando un controllo deve cambiare.

### Gli script di controllo

Uno script di controllo esce con 0 quando il controllo è superato, 1 quando è fallito, 3 quando non è stato eseguito e
2 per un comando sbagliato. Negli script di `sec-skills` e `ops-skills`, «non eseguito» è 2.

Gli script sono una copia nel tuo progetto: non seguono un aggiornamento del plugin finché non lo chiedi, e gli script
nuovi possono trovare più problemi.

## Che cosa contiene

| Skill | Che cosa fa |
|---|---|
| [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/) | Prepara un progetto in tre passi, o descrive il frontend che hai |
| [`ui-tokens`](/eng-skills/ui-skills/skills/ui-tokens/) | Modifica i design token e tiene allineati gli stili compilati |
| [`ui-kit`](/eng-skills/ui-skills/skills/ui-kit/) | Aggiunge o modifica un componente del kit |
| [`ui-prototype`](/eng-skills/ui-skills/skills/ui-prototype/) | Risolve una domanda aperta su un flusso con una pagina usa e getta |
| [`ui-mockup`](/eng-skills/ui-skills/skills/ui-mockup/) | Disegna una schermata come apparirà, con i suoi stati, da approvare prima che sia costruita |
| [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/) | Costruisce una schermata con i componenti del kit, con tutti i suoi stati |
| [`ui-check`](/eng-skills/ui-skills/skills/ui-check/) | Esegue i controlli e ne legge i report |

## Agenti

- [`ui-reviewer`](/eng-skills/ui-skills/agents/ui-reviewer/): rivede una pull request, in sola lettura, per ciò che i
  controlli non possono vedere, come i componenti che sono quasi il duplicato l'uno dell'altro. Lo propone `ui-check`.

Usa il modello della tua sessione, o quello che imposti per i subagent con `CLAUDE_CODE_SUBAGENT_MODEL`. In Claude Code è
giallo, il colore degli agenti che leggono file ed eseguono comandi.

## Installazione

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install ui-skills@mrbogomips
```

**Skill installabili da sole: no, solo il plugin.** Le skill condividono gli script e ti mandano dall'una all'altra.

## Avvio rapido

```text
Describe this frontend: components, values written by hand, use of the theme variables.
```

Ottieni i conteggi, con i primi file e le prime righe di ciascuno, e nel progetto non cambia nulla. Per avviare il
setup, chiedi: «Prepara questo frontend perché resti coerente, solo il primo passo.»

## Requisiti

- Node.js 22.12 o successivo. Il setup richiede un frontend in React e TypeScript; a un prototipo o a un mockup non
  serve alcun setup, e un mockup funziona con qualunque tecnologia.
- I passi 2 e 3 del setup usano Vite e Storybook 11, provato dalla 11.0.2 alla 11.1.0.

## Configurazione

Ogni skill, tranne `ui-mockup`, tiene le scelte del progetto in `.ui-skills/<skill>.md`, nel front matter YAML. Il file
è committato con il progetto. Modificalo a mano. Lo crea il setup, e una skill che non trova il proprio lo crea, tranne
`ui-check`. Il README della skill ne elenca le impostazioni, con i valori da cui parte il template. Non impostare mai
una stessa chiave in due file: il controllo `tailoring` allora fallisce, e gli altri riportano «non eseguito».

La variabile d'ambiente `HARNESS_TRACE_DIR`, che di default non è impostata, indica una cartella con il suo percorso
assoluto. Ogni esecuzione di una skill o di uno script aggiunge allora un evento a `ui-skills.jsonl` in quella
cartella: solo nomi, tempi ed esiti.

## Limiti

- Con gli altri framework ottieni la descrizione di ciò che c'è, e nessun setup.
- I controlli leggono i valori nei file `.css`. Sass, Less, classi utility e CSS in JavaScript non vengono controllati.
- I comandi e il workflow sono scritti per pnpm e GitHub Actions: con altri strumenti, adattali.

Il plugin segue [il metodo comune ai quattro plugin](/eng-skills/method/); [un'API, dalla richiesta alla
decisione](/eng-skills/story/) lo mostra al lavoro. Questa pagina viene dal
[README](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/README.md) del plugin.
