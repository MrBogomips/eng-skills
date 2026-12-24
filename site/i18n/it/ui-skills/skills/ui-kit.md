---
title: "Skill ui-kit: componenti del kit UI"
description: "Aggiunge o modifica un componente del kit UI, con una proposta approvata, un contratto scritto e una story testata per ogni variante, stato e tasto."
source: "plugins/ui-skills/skills/ui-kit/README.md"
sourceHash: "sha256:0fc55ab77003e4c6f8ad256ffb91eed118a8d7e25c2420d2c30c58b930370670"
---

Aggiunge un componente al tuo kit, o modifica il comportamento di uno esistente. Ottieni una breve proposta da
approvare, un contratto di ciò che il componente fa e il componente con una story testata per ogni voce del contratto.

## Perché

Un kit cresce per quasi duplicati: compare un secondo dialog perché nessuno ha cercato il primo, o nessuno riusciva a
capire che cosa coprisse. Questa skill prima cerca, chiede a una persona prima che un componente nasca, e ne scrive
varianti, stati e comportamento da tastiera prima del codice, così che la modifica successiva abbia qualcosa rispetto a
cui essere verificata.

## Uso

Chiedi con parole tue:

```text
We need a date picker in our components, we have none.
The button needs a busy state.
```

Per prima cosa ottieni la proposta, `ui/proposals/<component>.md`, che indica il componente più simile che hai. Il lavoro
prosegue quando chi approva ha compilato `approved_by` e `approved_on` in quel file: un sì in chat non basta. Una
correzione che non cambia varianti, stati, prop o tasti non richiede una proposta.

## Ingressi e uscite

- **Proposta**: `ui/proposals/<component>.md`.
- **Contratto**: `ui/contracts/<component>.md`, con le voci per varianti, stati e tastiera, ciascuna con la sua story.
- **Componente e story**: nella cartella del kit.
- **Riferimento al codice**: `ui/patterns/<pattern>.md`, il file e il commit che mostrano come il tuo progetto
  costruisce quel pattern. I componenti successivi lo seguono.

## Requisiti

- I controlli installati da [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md). I contratti e le story richiedono il suo passo 2.

## Configurazione

`.ui-skills/ui-kit.md`, nel suo front matter:

| Impostazione | Valore predefinito | Che cosa cambia |
|---|---|---|
| `kit_type` | `own-kit` | `adopted-library` quando il kit incapsula una libreria |
| `kit_packages` | nessuno | i package che solo il kit può importare; necessario con una libreria adottata |
| `kit_elements` | nessuno | gli elementi nativi che una schermata non può usare, perché il kit ha un componente apposito |
| `kit_dir` | `src/kit` | dove si trovano i componenti |
| `kit_class_prefix` | `kit-` | come iniziano i nomi delle classi del kit; con un elenco, i nuovi componenti prendono l'ultimo |
| `contracts_dir`, `proposals_dir`, `patterns_dir` | `ui/contracts`, `ui/proposals`, `ui/patterns` | dove vanno i file indicati sopra |
| `kit_approver` | `interface-owner` | chi approva una proposta |

## Limiti

- I controlli vedono che i campi di approvazione sono compilati, non chi li ha compilati.
- Un componente nuovo non ha un'immagine di riferimento finché la CI non ne produce una e una persona non la integra
  con un merge.

## Skill correlate

- **Alternativa**: [`ui-feature`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-feature/README.md): quando il kit ha già i componenti che servono a una schermata.
- **Si abbina a**: [`ui-tokens`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-tokens/README.md): quando il componente richiede un valore che nessun token fornisce.
- **Si abbina a**: [`ui-check`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-check/README.md): esegue i controlli e ne legge i report.
- **Si abbina a**: [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md): installa i controlli su cui questa skill si basa.
