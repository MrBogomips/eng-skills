---
title: "Skill ui-mockup: schermate da approvare"
description: "Disegna il mockup fedele di una schermata o di un percorso, nell'aspetto del prodotto e con i suoi stati, da approvare prima di costruire."
source: "plugins/ui-skills/skills/ui-mockup/README.md"
sourceHash: "sha256:19ca18e18299338aef4f2897fd98b4eaa51fefb232102dc1003f8a3c3e6c8f74"
---

Mostra come apparirà una schermata o un intero percorso, con l'aspetto del prodotto, perché sia approvato prima che
qualcuno lo costruisca: una pagina che si prova cliccando, un'immagine per ogni schermata e stato, e l'elenco di ciò che
è stato disegnato e approvato.

## Perché

Una schermata concordata a parole si giudica solo quando è costruita, quando cambiarla costa di più, e gli stati che
nessuno ha nominato li decide chi scrive il codice. Questa skill disegna gli stati, nomina quelli che ha lasciato fuori
e aspetta un sì. Non richiede alcun setup, funziona con qualunque tecnologia e non modifica alcun file sorgente. Quando
il prodotto non ha ancora uno stile, propone prima tre direzioni.

## Casi d'uso

### Vedere una schermata prima del codice

- **Contesto:** una biblioteca vuole una pagina per rinnovare i prestiti, e il personale al banco la userà ogni giorno.
- **Azione:** chiedi di vedere come apparirà prima che venga costruita.
- **Risultato:** il percorso dal menu alla conferma, con gli stati vuoto, di attesa e di errore, da aprire e approvare.

### Scegliere un aspetto

- **Contesto:** un prodotto nuovo ha pagine senza alcuno stile.
- **Azione:** chiedi come potrebbe apparire la prima schermata.
- **Risultato:** tre direzioni sulla stessa schermata; l'intero percorso segue in quella che scegli.

## Come funziona

Un tuo sì nella conversazione approva il mockup; una richiesta di costruire non lo è. Dove il piano del lavoro e il
mockup non coincidono, vale il piano.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Before we build it, show me how the loan renewal will look, errors included.
Change the confirmation: the new due date first. Then show me again.
```

## Ingressi e uscite

- **Legge**: componenti, stili, testi e menu del progetto, e il documento di design o il piano del lavoro quando ci sono.
- **Cartella del lavoro**: `<place>/changes/<name>/`, dove `<place>` è dove il tuo progetto tiene i documenti di lavoro,
  o la sua radice se non indica nulla. Una cartella `work/<name>/` o `design-<name>/` che il lavoro ha già viene usata
  così com'è.
- **Pagina**: `mockup/index.html` lì dentro, con ciò che le serve accanto: si apre con un doppio clic, dice se mostra il
  prodotto com'è oggi o come viene proposto e non ha link a nulla di pubblicato. Quando le schermate da valutare sono più
  d'una, comincia con il loro elenco numerato, ripetuto nella risposta: dove si trova ciascuna, che cosa guardare, quale
  richiesta risolve, se è nuova o cambiata.
- **Immagini**: `mockup/screens/`, una per schermata e stato.
- **Stato**: `status.md` della cartella del lavoro, creato con `State: in design` quando non c'è.
- **Elenco**: `mockup/states.md`: schermate e stati, ciò che non è stato disegnato e perché, testi nuovi, domande aperte,
  e chi ha approvato e quando.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Node.js solo per registrare le esecuzioni, quando l'ambiente chiede le tracce.
- Un browser per aprire la pagina. Per le immagini serve, nella sessione, qualcosa che possa catturare una pagina, come
  uno strumento per il browser; senza, ottieni solo la pagina, e la skill lo dice.
- Nessun setup, e qualunque tecnologia: nel progetto non si installa nulla.

## Limiti

- Il mockup è un disegno: non è codice del prodotto, i suoi dati sono inventati e si apre senza server né rete.
- La pagina è separata dal prodotto: confronta la schermata costruita con le immagini approvate.
- Non modifica file sorgente e non costruisce nulla. Un'approvazione qui non compila i campi di approvazione della
  matrice degli stati che `ui-feature` scrive.

## Skill correlate

- **Alternativa**: [`ui-prototype`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-prototype/README.md): pagine grigie, quando i passi del flusso sono ancora da decidere.
- **Alternativa**: [`ui-feature`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-feature/README.md): quando la schermata va costruita.
