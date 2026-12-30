---
title: "Skill ui-prototype: prototipi di flusso"
description: "Crea una pagina grigia cliccabile per una domanda aperta su un nuovo flusso, e registra chi decide e quando termina la prova. La pagina si butta."
source: "plugins/ui-skills/skills/ui-prototype/README.md"
sourceHash: "sha256:d1bc68e1af94a4596c301bed6c9d3e8f8d9cf97e0f572b8090a169543bbd7e77"
---

Permette di provare due o tre versioni di un flusso su una pagina grigia cliccabile prima che qualcuno lo costruisca, e
registra chi decide e quando termina la prova. La pagina si butta; la risposta resta.

## Perché

Un prototipo con i colori dell'applicazione riceve commenti sul suo aspetto, e tende a restare: qualcuno lo importa, o
nessuno ricorda più a che cosa servisse. Questa skill lo tiene grigio, in una cartella sua, accanto a una scheda che
registra la domanda, chi decide e quando termina la prova.

## Casi d'uso

### Decidere l'ordine di un flusso

- **Contesto:** un ambulatorio non sa se i pazienti debbano scegliere prima il medico o il giorno.
- **Azione:** chiedi qualcosa che la reception possa provare cliccando.
- **Risultato:** una pagina con entrambi gli ordini, che si apre con un doppio clic, e una scheda che dice che cosa
  osservare.

### Conservare la risposta

- **Contesto:** la prova è finita e qualcuno ha scelto.
- **Azione:** di' che cosa è stato scelto e perché.
- **Risultato:** l'esito nella scheda; dal passo 2 del setup, `ui-feature` lo copia nella matrice degli stati della
  schermata e, una volta approvata la matrice, elimina la cartella nella modifica che costruisce la prima schermata.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We can't agree on the order of these steps: make something people can click through before we build it.
We tried the two versions: the day first won, nobody got lost. Write it down.
```

## Configurazione

`.ui-skills/ui-prototype.md`, nel suo front matter: `prototype_dir`, che di default vale `prototypes`, è la cartella
dei prototipi. Non può essere vuota, né coincidere con la cartella dei sorgenti o con una che la contiene. Il file è
committato con il progetto.

## Ingressi e uscite

- **File delle impostazioni**: `.ui-skills/ui-prototype.md`, creato da `ui-setup`, o da questa skill quando manca, con
  la cartella dei prototipi: `prototypes/` di default. In un progetto meno recente la skill sposta quell'impostazione
  fuori da `.ui-skills/ui-feature.md`.
- **Pagina**: `prototypes/<flow>/index.html`, con stile e script al suo interno.
- **Scheda**: `prototypes/<flow>/README.md`: domanda, opzioni, che cosa osservare, chi decide, fine, esito. Ciò che
  nessuno ha detto resta `open`.

## Requisiti

- Un browser per aprire la pagina. La skill non richiede alcun setup né controlli installati.
- Con gli script installati da [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/), il controllo `ui-lint` segnala
  anche un prototipo che condivide file con l'applicazione (UI-C5) e un colore che non è un grigio (UI-C7).

## Limiti

- Serve per flussi e percorsi, non per confrontare aspetti: colori, componenti e stili dell'applicazione sono lasciati
  fuori di proposito. [`ui-mockup`](/eng-skills/ui-skills/skills/ui-mockup/) disegna l'aspetto vero.
- UI-C5 vede gli import e i file nominati negli elementi di pagina e nei file `.css`. Non vede il markup copiato,
  `require()`, `fetch`, altri siti né un percorso nella configurazione di build.
- UI-C7 legge le pagine e i file `.css`. Non vede i colori impostati da uno script o dati dal browser, né `lab`,
  `oklab` e `color()`; una tinta quasi grigia passa.
- `ui-feature` elimina un prototipo nella modifica che costruisce la prima schermata vera, una volta approvata la matrice degli stati che ne
  contiene l'esito. Quando non si costruirà nulla, la skill propone di eliminarlo.

## Skill correlate

- **Dopo questa**: [`ui-mockup`](/eng-skills/ui-skills/skills/ui-mockup/): quando i passi sono decisi e va approvato
  l'aspetto delle schermate.
- **Dopo questa**: [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/): costruisce la schermata vera a partire
  dall'esito, poi elimina il prototipo.
- **Si affianca a**: [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/): installa il controllo che tiene un prototipo
  grigio e separato.
