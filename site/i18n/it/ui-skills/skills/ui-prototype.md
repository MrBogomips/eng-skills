---
title: "Skill ui-prototype: prototipi di flusso"
description: "Crea una pagina grigia cliccabile che risolve una domanda aperta su un nuovo flusso, registra chi decide e quando, e la tiene separata dall'applicazione."
source: "plugins/ui-skills/skills/ui-prototype/README.md"
sourceHash: "sha256:be98b2ac50da23f12f8ff777b70305a0ce06dba8d6a16ca4e0d4592a720a6ee4"
---

Permette di provare due o tre versioni di un flusso su una pagina grigia cliccabile prima che qualcuno lo costruisca, e
registra chi decide e quando termina la prova. La pagina si butta; la risposta resta.

## Perché

Un prototipo con i colori dell'applicazione riceve commenti sul suo aspetto, e tende a restare: qualcuno lo importa, o
nessuno ricorda più a che cosa servisse. Questa skill lo tiene grigio, in una cartella propria, accanto a un documento
che registra la domanda, chi decide e quando termina la prova.

## Casi d'uso

### Decidere l'ordine di un flusso

- **Contesto:** un ambulatorio non sa se i pazienti debbano scegliere prima il medico o il giorno.
- **Azione:** chiedi qualcosa che la reception possa provare cliccando.
- **Risultato:** una pagina con entrambi gli ordini, che si apre con un doppio clic, e un documento che dice che cosa
  osservare.

### Conservare la risposta

- **Contesto:** la prova è finita e qualcuno ha scelto.
- **Azione:** di' che cosa è stato scelto e perché.
- **Risultato:** l'esito nel documento; dal passo 2 del setup, `ui-feature` lo sposta nella matrice degli stati della
  schermata ed elimina la cartella.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We can't agree on the order of these steps: make something people can click through before we build it.
We tried the two versions: the day first won, nobody got lost. Write it down.
```

## Ingressi e uscite

- **File di tailoring**: `.ui-skills/ui-prototype.md`, creato al primo uso, con la cartella dei prototipi:
  `prototypes/` se non indicato altro. In un progetto meno recente la skill sposta quell'impostazione
  fuori da `.ui-skills/ui-feature.md`.
- **Pagina**: `prototypes/<flow>/index.html`, con stile e script al suo interno.
- **Documento**: `prototypes/<flow>/README.md`: domanda, opzioni, che cosa osservare, chi decide, fine, esito. Ciò che
  nessuno ha detto resta `open`.

## Requisiti

- Un browser per aprire la pagina. La skill non richiede alcun setup né controlli installati.
- Con gli script installati da [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md), il controllo `ui-lint` segnala anche un prototipo che
  condivide file con l'applicazione (UI-C5) e un colore che non è un grigio (UI-C7).

## Configurazione

`.ui-skills/ui-prototype.md`, nel suo front matter: `prototype_dir`, il cui valore predefinito è `prototypes`, è la
cartella dei prototipi. Non può essere vuota, né coincidere con la cartella dei sorgenti o con una che la contiene.

## Limiti

- Serve per flussi e percorsi, non per confrontare l'aspetto: colori, componenti e stili dell'applicazione sono esclusi
  di proposito.
  [`ui-mockup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-mockup/README.md) disegna l'aspetto vero.
- UI-C5 vede gli import e i file citati negli elementi di pagina e nei file `.css`. Non vede il markup copiato,
  `require()`, `fetch`, altri siti né un percorso nella configurazione di build.
- UI-C7 legge le pagine e i file `.css`. Non vede i colori impostati da uno script o forniti dal browser, né `lab`,
  `oklab` e `color()`; una tinta quasi grigia passa.
- `ui-feature` elimina un prototipo con la prima schermata vera, una volta approvata la matrice degli stati che ne
  contiene l'esito. Quando non si costruirà nulla, la skill propone di eliminarlo.

## Skill correlate

- **Alternativa**: [`ui-feature`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-feature/README.md): quando i passi sono decisi e va costruita la schermata vera.
- **Alternativa**: [`ui-mockup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-mockup/README.md): quando i passi sono decisi e va approvato l'aspetto delle schermate.
