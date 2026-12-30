---
title: "Skill ui-kit: componenti del kit UI"
description: "Aggiunge o modifica un componente del kit UI, con una proposta approvata, un contratto scritto e una story testata per ogni variante, stato e tasto."
source: "plugins/ui-skills/skills/ui-kit/README.md"
sourceHash: "sha256:cebb92f878ca04aa2b8b51d0d149cce365fc8b6155b85bdaf12e850175170323"
---

Aggiunge un componente al tuo kit, o modifica il comportamento di uno esistente. Ottieni una breve proposta da
approvare, un contratto di ciò che il componente fa e il componente con una story testata per ogni voce del contratto.

## Perché

Un kit cresce per quasi duplicati: compare un secondo dialog perché nessuno ha cercato il primo, o nessuno riusciva a
capire che cosa coprisse. Questa skill prima cerca, chiede a una persona prima che un componente nasca, e ne scrive
varianti, stati e comportamento da tastiera prima del codice, così la modifica successiva ha qualcosa con cui essere
confrontata.

## Casi d'uso

### Aggiungere un componente che al kit manca

- **Contesto:** a una schermata di prenotazione serve un selettore di data, e il kit non ne ha.
- **Azione:** chiedi il componente.
- **Risultato:** una proposta che indica il componente più simile; quando è approvata, il contratto, poi il componente
  con una story testata per ogni voce.

### Cambiare ciò che un componente fa

- **Contesto:** al pulsante serve uno stato «occupato», e la sua proposta è stata approvata molto tempo fa.
- **Azione:** chiedi il nuovo stato.
- **Risultato:** la modifica viene aggiunta alla proposta, che torna a chi approva; poi il contratto, il pulsante e una
  story per il nuovo stato.

## Uso

Chiedi con parole tue:

```text
We need a date picker in our components, we have none.
The button needs a busy state.
```

Per prima cosa ottieni la proposta, `ui/proposals/<component>.md`, che indica il componente più simile che hai. Il
lavoro prosegue quando chi approva ha compilato `approved_by` e `approved_on` in quel file: un sì in chat non basta.
Una correzione che non cambia varianti, stati, prop o tasti non richiede una proposta.

## Configurazione

`.ui-skills/ui-kit.md`, nel suo front matter. Il file è committato con il progetto. `ui-setup` lo crea; se manca, lo
crea questa skill:

| Impostazione | Nel template | Che cosa cambia |
|---|---|---|
| `kit_type` | `own-kit` | `adopted-library` quando il kit incapsula una libreria |
| `kit_packages` | nessuno | i package che solo il kit può importare; necessario con una libreria adottata |
| `kit_elements` | nessuno | gli elementi nativi che una schermata non può usare, perché il kit ha un componente per loro |
| `kit_dir` | `src/kit` | dove si trovano i componenti |
| `kit_class_prefix` | `kit-` | come iniziano i nomi delle classi del kit; con un elenco, i nuovi componenti prendono l'ultimo |
| `contracts_dir`, `proposals_dir`, `patterns_dir` | `ui/contracts`, `ui/proposals`, `ui/patterns` | dove vanno i file indicati sopra |
| `kit_approver` | `interface-owner` | chi approva una proposta: un nome di ruolo da sostituire con il tuo, vedi [che cosa vale come approvazione](/eng-skills/ui-skills/#what-counts-as-an-approval) |

## Ingressi e uscite

- **File delle impostazioni**: il suo, `.ui-skills/ui-kit.md`, e `step` in `.ui-skills/ui-check.md`: al passo 1 non ci
  sono né contratti né story.
- **Proposta**: `ui/proposals/<component>.md`, scritta dalla skill; chi approva compila i due campi di approvazione.
- **Contratto**: `ui/contracts/<component>.md`, con le voci per varianti, stati e tastiera, ciascuna con la sua story.
- **Componente e story**: nella cartella del kit.
- **Riferimento al codice**: `ui/patterns/<pattern>.md`, il file e il commit che mostrano come il tuo progetto
  costruisce quel pattern. Viene scritto più tardi, in una modifica a sé, quando il codice è sul branch di `base_ref`.
  I componenti successivi lo seguono.

## Requisiti

- I controlli installati da [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/). I contratti e le story richiedono il
  suo passo 2.

## Limiti

- I controlli vedono che i campi di approvazione sono compilati, non chi li ha compilati.
- Un componente nuovo non ha un'immagine di riferimento finché la CI non ne produce una e una persona non ne fa il
  merge.

## Skill correlate

- **Alternativa**: [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/): quando il kit ha già i componenti che
  servono a una schermata. Quando a una schermata serve una modifica al kit, `ui-feature` segue questa skill per quella
  parte, nella stessa modifica.
- **Si affianca a**: [`ui-tokens`](/eng-skills/ui-skills/skills/ui-tokens/): quando al componente serve un valore che
  nessun token dà.
- **Si affianca a**: [`ui-check`](/eng-skills/ui-skills/skills/ui-check/): esegue i controlli e ne legge i report.
- **Si affianca a**: [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/): installa i controlli su cui questa skill si
  basa.
- **Revisore**: [`ui-reviewer`](/eng-skills/ui-skills/agents/ui-reviewer/): cerca componenti quasi duplicati e story
  che non dimostrano nulla.
