---
title: "Skill delivery: pipeline CI/CD e branch"
description: "Progetta, velocizza, descrive e rivede le pipeline CI/CD, con GitHub Actions; decide branch e approvazioni; trova le vie di attacco ai workflow."
source: "plugins/ops-skills/skills/delivery/README.md"
sourceHash: "sha256:9f7c143bc11471e438fe11814f619c4a67728bb0b1d1d9a2ece0d5f7829b2915"
---

Progetta, velocizza, descrive e rivede le pipeline CI/CD, a partire da GitHub Actions. Stabilisce anche quali branch esistono,
che cosa li protegge e chi approva, e trova i modi in cui un esterno può attaccare i workflow. Ciò che si è deciso va in un
file, e alcuni check confrontano con quel file la pipeline e le impostazioni su GitHub.

## Perché

Una riscrittura frettolosa fa sembrare la pipeline più veloce: un filtro sui percorsi non esegue nulla per una cartella che
nessuno ha elencato, e nessuno ha misurato né prima né dopo. Questa skill misura prima le esecuzioni reali, e dice dove la
verifica completa continua ad avvenire.

Anche ciò che si è deciso smette di essere vero senza che nessuno se ne accorga. Un check viene disattivato proprio nella
modifica che avrebbe fermato; la policy dice che due persone leggono ogni modifica, ma l'impostazione non è mai stata
applicata. Qui sono entrambi dichiarati, e un check dice quando non valgono più. In un repository pubblico un commento o una
issue possono bastare per arrivare a un token: la review cerca le vie d'accesso note, una regola per ciascuna.

## Casi d'uso

### Rendere la pipeline più veloce o meno costosa

- **Contesto:** a ogni modifica girano tutti i job, oppure i minuti si esauriscono.
- **Azione:** chiedi di velocizzarla, o di impostare la CI/CD da zero.
- **Risultato:** una proposta con ciò che le ultime esecuzioni hanno misurato, i compromessi e il guadagno; i workflow
  quando approvi.

### Decidere branch e approvazioni

- **Contesto:** le correzioni si perdono tra un branch e l'altro, o in produzione è arrivata una modifica che nessuno ha letto.
- **Azione:** chiedi come organizzare i branch, che cosa proteggere e chi approva.
- **Risultato:** la policy registrata, una pagina per chi contribuisce, i workflow allineati e i passi per chi può cambiare
  le impostazioni su GitHub.

### Sapere se un esterno può entrare

- **Contesto:** il repository è pubblico e i workflow hanno dei token.
- **Azione:** chiedi se qualcuno dall'esterno può attaccarti attraverso i workflow.
- **Risultato:** rilievi con gravità fissa, il punto e la correzione.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We spend too many GitHub Actions minutes on this repo.
How should we organise our branches, and who has to approve?
Can someone from outside attack us through our workflows?
How do we branch today, and what is protected?
```

Al primo utilizzo crea il suo file di tailoring, poi aspetta la tua approvazione prima di cambiare qualsiasi altra cosa,
salvo una correzione limitata a un solo file. Quando non può chiedere a te, prosegue e segna come assunzione ogni scelta
ancora aperta.

La skill copia i suoi check nel progetto. Eseguili dalla radice del progetto, con `--tailoring <path>` se il file di
tailoring non è nella posizione predefinita:

```sh
python3 .github/scripts/delivery_gates.py map
python3 .github/scripts/delivery_gates.py guard --base origin/main
python3 .github/scripts/delivery_gates.py protection --repo OWNER/NAME
```

## Ingressi e uscite

- **File di tailoring**: `.ops-skills/delivery.md`, vedi [Configurazione](#configuration).
- **Workflow**: i file in `.github/workflows/`, con un rilevatore delle modifiche quando al repository serve.
- **[Check](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/references/checks.md)**. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Check | Fallisce quando |
  |---|---|
  | `map` (`delivery-map`) | i gate, i percorsi e i branch dichiarati non corrispondono ai workflow |
  | `guard` (`gate-guard`) | una modifica allenta un gate o una protezione e tocca altro oltre al file di tailoring e ai workflow |
  | `protection` (`branch-protection`) | su un branch GitHub impone meno di quanto dichiarato; eseguilo in modo pianificato |

- **Misure**: un report sulle esecuzioni recenti, per confrontare il prima e il dopo.
- **Review**: rilievi secondo le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/references/rules.md) da `OPS-D1` a `OPS-D23`, e un blocco finale leggibile da uno script.
  Legge l'intera pipeline, non solo l'ultima modifica, e non scrive nulla.
- **Ricognizione**: un report a forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo, e PyYAML per i check.
- La GitHub CLI `gh`, con l'accesso effettuato, per misurare le esecuzioni e confrontare le protezioni. Senza, i guadagni
  sono stime e le protezioni non vengono confrontate.
- Facoltativo: [`zizmor`](https://docs.zizmor.sh/), uno scanner pubblico di workflow. Senza, gli attacchi si cercano solo
  leggendo.

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/delivery.md`, o del percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
del progetto. La skill crea il file al primo utilizzo, compila ciò che il repository mostra e chiede il resto una volta sola.
Una chiave senza un valore noto viene omessa. [Tutte le chiavi nel dettaglio](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/references/configuration.md).

| Chiave | Che cosa imposta | Se manca |
|---|---|---|
| `security_policy` | che cosa fa una progettazione con un rilievo di sicurezza: `enforce` lo corregge, `report` lo elenca, `ignore` non lo cerca; una review li riporta con qualsiasi valore | `report` |
| `cost_context`, `visibility` | quanto pesano i minuti fatturati | letto dal repository, oppure un'assunzione dichiarata |
| `required_checks` | i check necessari per un merge | letti da GitHub |
| `platforms`, `integration_branch` | dove gira la pipeline, e verso quale branch puntano le pull request | letti dal repository |
| `scoping`, `safety_net` | come si scelgono i job in base ai percorsi modificati, e dove girano comunque quelli esclusi | ogni modifica esegue tutto |
| `branches` | ruolo, profondità di verifica e protezione di ciascun branch | un solo branch di integrazione |
| `branching` | il modello di branching | non si controllano il modello né che ogni branch dichiari una protezione; ciò che è dichiarato si controlla comunque |
| `gates`, `paths` | i check bloccanti e la mappa dei percorsi | senza gate: `map` fallisce; senza percorsi: ogni modifica esegue tutto |
| `pin_platform_actions` | come si fissa la versione delle action della piattaforma stessa: `sha` o `tag` | come fanno i workflow |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata al percorso assoluto di una cartella, ogni esecuzione della skill
e dei suoi script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Limiti

- Misure e check funzionano solo su GitHub. Altrove le regole si applicano leggendo, e ogni guadagno è una stima.
- Nessuna protezione è in vigore finché una persona non la applica: la skill non cambia le impostazioni su GitHub.
- `guard` vede un gate o una protezione rimossi o allentati, non un job svuotato dei suoi step né un branch a cui è stata
  data una `verification` più leggera. Protegge solo se è esso stesso un check richiesto.
- `protection` non legge chi può aggirare un ruleset, e solo un amministratore può leggere la protezione classica di un branch.
- Non diagnostica perché una singola esecuzione è fallita, e non esegue la review di sicurezza del codice applicativo.

## Skill correlate

- **Alternativa**: [`cicd-pipelines`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/cicd-pipelines/README.md) è la forma precedente di questa skill, ancora in `eng-skills`, il cui changelog annuncerà la versione che la rimuove. Usa questa: alla prima esecuzione copia le impostazioni da `.eng-skills/cicd-pipelines.md` e conserva quel file.
