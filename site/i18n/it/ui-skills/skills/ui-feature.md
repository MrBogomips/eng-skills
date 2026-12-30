---
title: "Skill ui-feature: schermate e stati"
description: "Costruisce o modifica una schermata con i componenti del kit UI, con una matrice degli stati approvata da una persona e una story testata per ciascuno."
source: "plugins/ui-skills/skills/ui-feature/README.md"
sourceHash: "sha256:75f9b2f1460bd508d8fcaa4d72ff88c7194d0d1a041b49db4a71864cc5f7df92"
---

Costruisce una pagina, un modulo o un elenco a partire dai componenti del tuo kit. Ottieni una matrice degli stati che
gli utenti possono vedere, da far approvare a una persona, poi la schermata con una story che verifica ogni stato su
dati simulati.

## Perché

Il caso in cui tutto va bene viene costruito e mostrato. Gli stati di caricamento, vuoto e di errore li scoprono più
tardi gli utenti, e a quel punto nessuno ricorda se siano stati decisi o dimenticati. Questa skill elenca gli stati
prima del codice, uno per ogni errore che l'API dichiara per le chiamate della schermata, e uno stato senza test fa
fallire il controllo.

## Casi d'uso

### Costruire una pagina con tutti gli stati

- **Contesto:** le persone devono fare domanda online per un orto comunale, e l'API può rifiutare una richiesta per tre
  motivi.
- **Azione:** chiedi la pagina.
- **Risultato:** una matrice degli stati da approvare, con una riga per ogni errore; poi la pagina, con una story
  testata per ogni stato.

### Costruire il flusso che è stato provato

- **Contesto:** un prototipo ha deciso quale passo viene prima.
- **Azione:** di' che cosa è stato scelto e chiedi le schermate vere.
- **Risultato:** la scelta entra nella matrice degli stati; quando la matrice è approvata, viene costruita la prima
  schermata e con essa viene eliminata la cartella del prototipo.

## Uso

Chiedi con parole tue:

```text
Build the page where people apply for a garden plot: name, email and phone, then Send.
The list of requests needs a filter by status.
```

Per prima cosa ottieni la matrice, `ui/features/<screen>/states.md`. Il lavoro prosegue quando chi approva ha compilato
`approved_by` e `approved_on` in quel file: un sì in chat non basta. Una modifica che non altera alcuno stato non
richiede una nuova approvazione.

## Configurazione

`.ui-skills/ui-feature.md`, nel suo front matter. Il file è committato con il progetto. `ui-setup` lo crea; se manca, lo
crea questa skill, in una modifica a sé prima della schermata:

| Impostazione | Nel template | Che cosa cambia |
|---|---|---|
| `features_dir` | `src/features` | dove si trovano le schermate |
| `matrices_dir` | `ui/features` | dove vanno le matrici |
| `feature_patterns_dir` | `ui/patterns` | dove vanno i riferimenti al codice |
| `data_dir` | `src/data` | il livello dati, che solo i container possono importare |
| `container_suffix` | `.container.tsx` | come termina il nome del file di un container |
| `feature_approver` | `frontend-owner` | chi approva una matrice: un nome di ruolo da sostituire con il tuo, vedi [che cosa vale come approvazione](/eng-skills/ui-skills/#what-counts-as-an-approval) |

## Ingressi e uscite

- **File delle impostazioni**: il suo, `.ui-skills/ui-feature.md`; legge anche `step` in `.ui-skills/ui-check.md`,
  `api_simulation` in `.ui-skills/ui-setup.md` e `prototype_dir` in `.ui-skills/ui-prototype.md`.
- **Prototipo**: per un flusso nuovo, le schede in `prototypes/`. Quando i passi non sono decisi e nessuno li ha
  provati, la skill si ferma e ti manda a `ui-prototype`. Quando la scelta è stata fatta, entra nella matrice, e la
  skill **elimina la cartella del prototipo** nella modifica che costruisce la prima schermata, una volta approvata la matrice. Al passo 1 del
  setup la matrice non c'è, e la cartella resta.
- **Mockup approvato**: `mockup/states.md` del lavoro, quando c'è: la matrice parte anche da quello. Dove il piano del
  lavoro e il mockup non coincidono, vale il piano.
- **Matrice degli stati**: `ui/features/<screen>/states.md`, scritta dalla skill; chi approva compila i due campi di
  approvazione. Contiene gli stati, la story di ciascuno, i codici di errore dell'API a cui risponde, e dice se la
  modifica si limita a comporre il kit, lo modifica o apre un flusso nuovo.
- **Schermata e story di pagina**: nella cartella delle feature, con la parte che recupera i dati separata da quella
  che li mostra.
- **Riferimento al codice**: `ui/patterns/<pattern>.md`, il file e il commit che mostrano come il tuo progetto
  costruisce una pagina con dati remoti o un modulo. Viene scritto più tardi, in una modifica a sé, quando il codice è
  sul branch di `base_ref`. Le schermate successive lo seguono.

## Requisiti

- I controlli installati da [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/). La matrice e le story richiedono il
  suo passo 2.

## Limiti

- I controlli vedono che i campi di approvazione sono compilati, non chi li ha compilati.
- I codici di errore vengono confrontati con gli stati solo quando `.ui-skills/ui-setup.md` indica il contratto
  dell'API e lo schema che ne elenca i codici.
- I dati simulati dicono come la schermata reagisce al backend, non che il backend risponda così.
- Una schermata più vecchia del setup riceve la sua matrice la prima volta che una modifica la tocca.

## Skill correlate

- **Prima di questa**: [`ui-prototype`](/eng-skills/ui-skills/skills/ui-prototype/): quando i passi del flusso sono
  ancora da decidere.
- **Prima di questa**: [`ui-mockup`](/eng-skills/ui-skills/skills/ui-mockup/): quando l'aspetto della schermata va
  approvato prima di scrivere codice.
- **Alternativa**: [`ui-kit`](/eng-skills/ui-skills/skills/ui-kit/): quando la modifica riguarda solo un componente del
  kit. Quando alla schermata serve una modifica al kit, questa skill segue `ui-kit` per quella parte, nella stessa
  modifica.
- **Si affianca a**: [`ui-tokens`](/eng-skills/ui-skills/skills/ui-tokens/): quando alla schermata serve un valore che
  nessun token dà.
- **Si affianca a**: [`ui-check`](/eng-skills/ui-skills/skills/ui-check/): esegue i controlli e ne legge i report.
- **Si affianca a**: [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/): installa i controlli su cui questa skill si
  basa.
- **Revisore**: [`ui-reviewer`](/eng-skills/ui-skills/agents/ui-reviewer/): cerca stati mancanti, viste che si occupano
  dei dati e story che non dimostrano nulla.
