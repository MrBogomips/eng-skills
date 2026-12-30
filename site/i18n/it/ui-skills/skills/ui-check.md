---
title: "Skill ui-check: controlli del frontend"
description: "Esegue i controlli di un frontend nella misura giusta per ogni modifica, ne legge i report e tiene distinto «non eseguito» da «superato»."
source: "plugins/ui-skills/skills/ui-check/README.md"
sourceHash: "sha256:5b894c6ccfd5b2ae2093c5774312dc181733073ff993f79a152a3c9364bf787a"
---

Esegue i due livelli di controlli installati da `ui-setup`: uno veloce prima di considerare chiusa una modifica, uno
lento in CI. Legge il report, dice quale parte è rossa o non è stata eseguita, e non fa mai passare un controllo
modificando il controllo.

## Perché

Un controllo serve solo finché le persone lo lanciano e se ne fidano. Uno che dura dieci minuti viene saltato, e uno
che non è partito ma risulta verde è peggio di nessun controllo. Qui ogni esecuzione è dimensionata sulla modifica,
l'esecuzione completa resta in CI e una parte non eseguita viene segnalata come tale.

## Casi d'uso

### Chiudere una modifica

- **Contesto:** hai cambiato lo stile di una pagina e vuoi sapere se hai finito.
- **Azione:** chiedi di eseguire i controlli su ciò che hai modificato.
- **Risultato:** il livello veloce sulle parti che la modifica raggiunge, con la regola e il punto di ogni problema; le
  parti saltate sono elencate come saltate.

### Approvare immagini nuove

- **Contesto:** in CI il livello lento termina con «non eseguito», perché un nuovo componente del kit non ha
  un'immagine di riferimento.
- **Azione:** chiedi che cosa fare.
- **Risultato:** la pull request, o il link per aprirla, con le immagini candidate: vanno riviste e unite con un merge
  per prime; poi il tuo branch viene aggiornato dalla sua base e il livello può essere eseguito con quelle.

## Come funziona

### I due livelli

| Livello | Quando | Che cosa controlla |
|---|---|---|
| Veloce | a ogni chiusura; per intero in CI su ogni pull request | impostazioni, versione di Storybook, token, linter, regole di stile e di confine, tipi, contratti e stati coperti da story, tipi dell'API e codici di errore, il percorso della modifica, riferimenti al codice, test delle story con accessibilità |
| Lento | in CI | build, immagini dei componenti del kit e delle pagine chiave, flussi end-to-end con una scansione di accessibilità delle pagine |

Una parte che arriva con un passo successivo del setup è elencata come non installata. Regole e controlli sono nella
cartella `references/` di ogni skill: UI-A e UI-D qui, UI-T in `ui-tokens`, UI-K in `ui-kit`, UI-C in `ui-feature`.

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
problema; il linter, il type checker e i test delle story stampano il proprio output. Il codice di uscita è 0 quando
il controllo è superato, 1 quando è fallito, 3 quando non è stato eseguito e 2 per un comando sbagliato.

## Configurazione

`.ui-skills/ui-check.md`, nel suo front matter. Un percorso che nessuna parte elenca nel proprio `when`, e che non è
nemmeno in `unchecked_paths`, fa eseguire l'intero livello. `ui-setup` crea il file dal template. Il file è committato
con il progetto.

| Impostazione | Nel template | Che cosa cambia |
|---|---|---|
| `levels` | le parti del template | i comandi di ogni livello e i percorsi che fanno eseguire ciascuno |
| `changed_levels` | `[slow]` | i livelli che, su una pull request, eseguono solo ciò che la modifica raggiunge |
| `integration_branch` | `main` | il branch in cui ogni livello viene eseguito per intero |
| `promotion_branches` | nessuno | i branch in cui una modifica entra solo dopo un'esecuzione completa |
| `base_ref` | `origin/main` | ciò con cui si confronta una modifica. Vince l'opzione `--base`, poi la variabile `UI_CHECK_BASE`, poi questa; i riferimenti al codice ignorano la variabile |
| `protected_in_feature_changes` | controlli, configurazione, riferimenti | ciò che una modifica a una schermata non può toccare |
| `level_budget_seconds` | `{fast: 120}` | oltre questa soglia il livello avvisa |
| `unchecked_paths` | documenti e file degli agenti | i percorsi che non servono a nessun controllo |
| `ci_only_levels` | `[slow]` | i livelli che non vengono eseguiti fuori dalla CI |
| `step` | `1` | il passo del setup; lo alza `ui-setup`. Senza la chiave, i controlli la leggono come `3`, l'ultimo |
| `storybook_major` | `11` | la versione major di Storybook accettata dai controlli |
| `source_dir`, `scan_dirs` | `src`, `[src, tests, .storybook]` | il codice dell'applicazione e tutte le cartelle lette dalle regole di stile e di confine |
| `import_aliases` | nessuno | gli alias di import di `tsconfig.json`, come `{'@/': 'src/'}` |
| `violations_baseline`, `visual_dir`, `storybook_static_dir` | `ui/violations/baseline.json`, `ui/visual`, `storybook-static` | dove si trovano la baseline, le immagini di riferimento e lo Storybook compilato |
| `key_page_tag` | `key-page` | il tag delle story di pagina confrontate con un'immagine di riferimento |
| `visual_command` | un comando `pnpm exec playwright` | come si confrontano le immagini; cambialo se usi un altro package manager |

## Ingressi e uscite

- **File delle impostazioni**: `.ui-skills/ui-check.md`. La skill non lo crea mai. Quando un'esecuzione completa trova
  un difetto che un'esecuzione ridotta ha lasciato passare, la skill aggiunge il percorso al `when` della parte che
  l'ha trovato, in una modifica a sé.
- **Baseline**: `ui/violations/baseline.json`, le violazioni che c'erano prima del setup. Possono solo diminuire, e lo
  stesso vale per le disattivazioni di regole inline e per i test saltati. Dopo averne corrette alcune, abbassala in
  una modifica a sé, con `ui-check.mjs ui-lint --update-baseline`.
- **Immagini di riferimento**: `ui/visual/`, prodotte solo in CI. Quando alcune mancano o sono diverse, la CI invia le
  immagini candidate a `visual-references/<branch>`, perché una persona le riveda e ne faccia il merge.

## Requisiti

- I controlli installati da [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/).

## Limiti

- Gli script leggono il testo delle story: se un'asserzione passa lo si sa solo dai test delle story, e se dimostra
  qualcosa spetta a un revisore dirlo.
- Un codice di errore dell'API richiede uno stato in qualche schermata: il controllo non sa dire in quale.
- Il livello lento non viene eseguito sul tuo computer.

## Skill correlate

- **Si affianca a**: [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/): installa i controlli e ne aggiorna gli
  script.
- **Si affianca a**: [`ui-tokens`](/eng-skills/ui-skills/skills/ui-tokens/): corregge ciò che trovano i controlli sui
  token e sugli stili.
- **Si affianca a**: [`ui-kit`](/eng-skills/ui-skills/skills/ui-kit/): corregge ciò che i controlli trovano in un
  componente.
- **Si affianca a**: [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/): corregge ciò che i controlli trovano in
  una schermata.
- **Revisore**: [`ui-reviewer`](/eng-skills/ui-skills/agents/ui-reviewer/): viene proposto su una pull request che
  aggiunge componenti del kit o stati di una schermata, o che cambia i livelli o i workflow di CI.
