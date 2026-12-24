---
title: "Skill ui-check: controlli del frontend"
description: "Esegue i controlli di un frontend nella misura giusta per ogni modifica, ne legge i report e tiene distinto «non eseguito» da «superato»."
source: "plugins/ui-skills/skills/ui-check/README.md"
sourceHash: "sha256:46a38d4c2a78d23654bfbd495fd17178b04eab970b380606a291f09aa31de82e"
---

Esegue i due livelli di controlli installati da `ui-setup`: uno veloce prima di considerare chiusa una modifica, uno
lento in CI. Legge il report, dice quale parte è rossa o non è stata eseguita, e non fa mai passare un controllo
modificando il controllo.

## Perché

Un controllo serve solo finché le persone lo lanciano e se ne fidano. Uno che dura dieci minuti viene saltato, e uno
che non è partito ma risulta verde è peggio di nessun controllo. Qui ogni esecuzione è dimensionata sulla modifica,
l'esecuzione completa resta in CI e una parte non eseguita viene segnalata come tale.

## Uso

Chiedi con parole tue, oppure lancia tu gli script:

```text
Run the checks on what I changed.
level fast fails with UI-T3 on src/pages/PlotsPage.css. What do I do?
```

```sh
node .ui-skills/scripts/ui-check.mjs level fast --changed   # what the change reaches
node .ui-skills/scripts/ui-check.mjs level fast             # everything
node .ui-skills/scripts/ui-check.mjs                        # lists the single checks and their options
```

Ottieni l'esito e il tempo di ogni parte. I controlli propri del plugin indicano la regola e il punto di ogni
problema; il linter, il type checker e i test delle story stampano il proprio output. Il codice di uscita è 0 quando il
controllo è superato, 1 quando fallisce, 3 quando non è stato eseguito e 2 per un comando errato.

## Ingressi e uscite

- **Baseline**: `ui/violations/baseline.json`, le violazioni che c'erano prima del setup. Possono solo diminuire, e lo
  stesso vale per le disattivazioni di regole inline e per i test saltati. Dopo averne corrette alcune, abbassala in una
  modifica a sé, con `ui-check.mjs ui-lint --update-baseline`.
- **Immagini di riferimento**: `ui/visual/`, prodotte solo in CI. Quando alcune mancano o differiscono, la CI invia le
  immagini candidate a `visual-references/<branch>`, perché una persona le riveda e le integri con un merge.

## Requisiti

- I controlli installati da [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md).

## Configurazione

`.ui-skills/ui-check.md`, nel suo front matter. Un percorso che nessuna parte elenca nel proprio `when`, e che non è
nemmeno in `unchecked_paths`, fa eseguire l'intero livello.

| Impostazione | Valore predefinito | Che cosa cambia |
|---|---|---|
| `levels` | le parti del template | i comandi di ogni livello e i percorsi che fanno eseguire ciascuno |
| `changed_levels` | `[slow]` | i livelli che, su una pull request, eseguono solo ciò che la modifica raggiunge |
| `integration_branch` | `main` | il branch in cui ogni livello viene eseguito per intero |
| `promotion_branches` | nessuno | i branch in cui una modifica entra solo dopo un'esecuzione completa |
| `base_ref` | `origin/main` | ciò con cui si confronta una modifica. Prevale l'opzione `--base`, poi la variabile `UI_CHECK_BASE`, poi questa; i riferimenti al codice dei pattern ignorano la variabile |
| `protected_in_feature_changes` | controlli, configurazione, riferimenti | ciò che una modifica a una schermata non può toccare |
| `level_budget_seconds` | `{fast: 120}` | oltre questa soglia il livello avvisa |
| `unchecked_paths` | documenti e file degli agenti | i percorsi che non richiedono alcun controllo |
| `ci_only_levels` | `[slow]` | i livelli che non vengono eseguiti fuori dalla CI |
| `step` | `1` | il passo del setup; lo alza `ui-setup` |
| `storybook_major` | `11` | la versione major di Storybook accettata dai controlli |
| `source_dir`, `scan_dirs` | `src`, `[src, tests, .storybook]` | il codice dell'applicazione e tutte le cartelle lette dalle regole di stile e di confine |
| `import_aliases` | nessuno | gli alias di import di `tsconfig.json`, come `{'@/': 'src/'}` |
| `violations_baseline`, `visual_dir`, `storybook_static_dir` | `ui/violations/baseline.json`, `ui/visual`, `storybook-static` | dove si trovano la baseline, le immagini di riferimento e lo Storybook compilato |
| `key_page_tag` | `key-page` | il tag delle story di pagina confrontate con un'immagine di riferimento |
| `visual_command` | un comando `pnpm exec playwright` | come si confrontano le immagini; cambialo se usi un altro package manager |

## Limiti

- Gli script leggono il testo delle story: se un'asserzione passa lo si sa solo dai test delle story, e se dimostra
  qualcosa spetta a un revisore dirlo.
- Un codice di errore dell'API richiede uno stato in qualche schermata: il controllo non sa dire in quale.
- Il livello lento non viene eseguito sul tuo computer.

## I due livelli

| Livello | Quando | Che cosa controlla |
|---|---|---|
| Veloce | a ogni chiusura; per intero in CI su ogni pull request | impostazioni, versione di Storybook, token, linter, regole di stile e di confine, tipi, contratti e stati coperti da story, tipi dell'API e codici di errore, il percorso della modifica, riferimenti al codice, test delle story con accessibilità |
| Lento | in CI | build, immagini dei componenti del kit e delle pagine chiave, flussi end-to-end con una scansione di accessibilità delle pagine |

Una parte che arriva con un passo successivo del setup è elencata come non installata. Regole e controlli sono nella
cartella `references/` di ogni skill: UI-A e UI-D qui, UI-T in `ui-tokens`, UI-K in `ui-kit`, UI-C in `ui-feature`.

## Skill correlate

- **Si abbina a**: [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md): installa i controlli e ne aggiorna gli script.
- **Si abbina a**: [`ui-tokens`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-tokens/README.md): corregge ciò che trovano i controlli sui token e sugli stili.
- **Si abbina a**: [`ui-kit`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-kit/README.md): corregge ciò che i controlli trovano in un componente.
- **Si abbina a**: [`ui-feature`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-feature/README.md): corregge ciò che i controlli trovano in una schermata.
