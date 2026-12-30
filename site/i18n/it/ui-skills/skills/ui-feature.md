---
title: "Skill ui-feature: schermate e stati"
description: "Costruisce o modifica una schermata con i componenti del kit UI, con un elenco degli stati approvato da una persona e una story testata per ciascuno."
source: "plugins/ui-skills/skills/ui-feature/README.md"
sourceHash: "sha256:f46f3487b054f7d94912f7a553ba03f3c8c836932047219388ebf26ce414a150"
---

Costruisce una pagina, un modulo o un elenco a partire dai componenti del tuo kit. Ottieni l'elenco degli stati che gli
utenti possono vedere, da far approvare a una persona, poi la schermata con una story che verifica ogni stato su dati
simulati.

## Perché

Il caso in cui tutto va bene viene realizzato e mostrato. Gli stati di caricamento, vuoto e di errore li scoprono più tardi gli
utenti, e a quel punto nessuno ricorda se siano stati decisi o dimenticati. Questa skill elenca gli stati prima del
codice, uno per ogni errore che l'API dichiara per le chiamate della schermata, e uno stato senza test fa fallire il
controllo.

## Uso

Chiedi con parole tue:

```text
Build the page where people apply for a plot: name, email and phone, then Send.
The list of requests needs a filter by status.
```

Per prima cosa ottieni la matrice, `ui/features/<screen>/states.md`. Il lavoro prosegue quando chi approva ha compilato
`approved_by` e `approved_on` in quel file: un sì in chat non basta. Una modifica che non altera alcuno stato non
richiede una nuova approvazione.

## Ingressi e uscite

- **Mockup approvato**: `mockup/states.md` del lavoro, quando c'è: la matrice parte anche da quello.
- **Matrice degli stati**: `ui/features/<screen>/states.md`: gli stati, la story di ciascuno, i codici di errore
  dell'API a cui risponde, e se la modifica si limita a comporre il kit, lo modifica o apre un flusso nuovo.
- **Schermata e story di pagina**: nella cartella delle funzionalità, con la parte che recupera i dati
  separata da quella che li mostra.
- **Riferimento al codice**: `ui/patterns/<pattern>.md`, il file e il commit che mostrano come il tuo progetto
  costruisce una pagina con dati remoti o un modulo. Le schermate successive lo seguono.

## Requisiti

- I controlli installati da [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md). La matrice e le story richiedono il suo passo 2.

## Configurazione

`.ui-skills/ui-feature.md`, nel suo front matter:

| Impostazione | Valore predefinito | Che cosa cambia |
|---|---|---|
| `features_dir` | `src/features` | dove si trovano le schermate |
| `matrices_dir` | `ui/features` | dove vanno le matrici |
| `feature_patterns_dir` | `ui/patterns` | dove vanno i riferimenti al codice |
| `data_dir` | `src/data` | il livello dati, che solo i container possono importare |
| `container_suffix` | `.container.tsx` | come termina il nome del file di un container |
| `feature_approver` | `frontend-owner` | chi approva una matrice |

## Limiti

- I controlli vedono che i campi di approvazione sono compilati, non chi li ha compilati.
- I codici di errore vengono confrontati con gli stati solo quando `.ui-skills/ui-setup.md` indica il contratto
  dell'API e lo schema che ne elenca i codici.
- I dati simulati dicono come la schermata reagisce al backend, non che il backend risponda così.
- Una schermata precedente al setup riceve la sua matrice la prima volta che una modifica la tocca.

## Skill correlate

- **Alternativa**: [`ui-prototype`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-prototype/README.md): quando i passi del flusso sono ancora da decidere.
- **Alternativa**: [`ui-mockup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-mockup/README.md): quando l'aspetto della schermata va approvato prima di scrivere codice.
- **Alternativa**: [`ui-kit`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-kit/README.md): quando la modifica riguarda solo un componente del kit.
- **Si abbina a**: [`ui-tokens`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-tokens/README.md): quando la schermata richiede un valore che nessun token fornisce.
- **Si abbina a**: [`ui-check`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-check/README.md): esegue i controlli e ne legge i report.
- **Si abbina a**: [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md): installa i controlli su cui questa skill si basa.
