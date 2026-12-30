---
title: "Skill delivery: pipeline CI/CD e branch"
description: "Progetta, velocizza, descrive e rivede le pipeline CI/CD, a partire da GitHub Actions, e stabilisce quali branch esistono e chi approva."
source: "plugins/ops-skills/skills/delivery/README.md"
sourceHash: "sha256:81ddf2a0be2c1a0aff30fe3ecd4554dc257b754958c109232b5d2d5236b532ed"
---

Progetta, velocizza, descrive e rivede le pipeline CI/CD, a partire da GitHub Actions. Stabilisce anche quali branch
esistono, che cosa li protegge e chi approva, e trova i modi in cui un esterno può attaccare i workflow. Ciò che si è
deciso va in un file, e dei controlli confrontano con quel file la pipeline e le impostazioni su GitHub.

## Perché

Una riscrittura frettolosa fa sembrare la pipeline più veloce: un filtro sui percorsi non esegue nulla per una cartella
che nessuno ha elencato, e nessuno ha misurato né prima né dopo. Questa skill misura prima le esecuzioni reali, e dice
dove si continua a fare la verifica completa.

Anche ciò che si è deciso smette di essere vero senza che nessuno se ne accorga. Un controllo viene disattivato proprio
nella modifica che avrebbe fermato; la policy dice che due persone leggono ogni modifica, ma l'impostazione non è mai
stata applicata. Qui si dichiarano entrambi, e un controllo dice quando non valgono più. In un repository pubblico un
commento o una issue possono bastare per arrivare a un token: la review cerca le vie d'accesso note, una regola per
ciascuna.

## Casi d'uso

### Rendere la pipeline più veloce o meno costosa

- **Contesto:** a ogni modifica girano tutti i job, oppure i minuti si esauriscono.
- **Azione:** chiedi di velocizzarla, o di impostare la CI/CD da zero.
- **Risultato:** una proposta con ciò che le ultime esecuzioni hanno misurato, i compromessi e il guadagno; i workflow
  quando approvi.

### Decidere branch e approvazioni

- **Contesto:** le correzioni si perdono tra un branch e l'altro, o in produzione è arrivata una modifica che nessuno
  ha letto.
- **Azione:** chiedi come organizzare i branch, che cosa proteggere e chi approva.
- **Risultato:** la policy messa per iscritto, una pagina per chi contribuisce, i workflow allineati e i passi per chi
  può cambiare le impostazioni su GitHub.

### Sapere se un esterno può entrare

- **Contesto:** il repository è pubblico e i workflow hanno dei token.
- **Azione:** chiedi se qualcuno dall'esterno può attaccarti attraverso i workflow.
- **Risultato:** rilievi con una gravità fissa, il punto e la correzione.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We spend too many GitHub Actions minutes on this repo.
How should we organise our branches, and who has to approve?
Can someone from outside attack us through our workflows?
How do we branch today, and what is protected?
```

Per un design o una decisione sui branch, la skill crea il suo file delle impostazioni se non c'è, poi aspetta
la tua approvazione prima di cambiare qualsiasi altra cosa, salvo una correzione limitata a un solo file. Quando non
può chiedertelo, prosegue e segna come assunzione ogni scelta ancora aperta. Una review o una descrizione non creano il
file.

La skill copia i suoi controlli nel progetto. Eseguili dalla radice del progetto, con `--tailoring <path>` se il file
delle impostazioni non è nella posizione predefinita:

```sh
python3 .github/scripts/delivery_gates.py map
python3 .github/scripts/delivery_gates.py guard --base origin/main
python3 .github/scripts/delivery_gates.py protection --repo OWNER/NAME
```

## Configurazione

Le chiavi stanno nel front matter YAML di `.ops-skills/delivery.md`, o del percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. Un design o una decisione sui branch creano il file, lo compilano con ciò che il
repository mostra e chiedono il resto una volta sola. Una review no; una descrizione può proporlo, e lo scrive solo se
sei d'accordo. Il file è committato con il progetto. Una chiave senza un valore noto viene omessa. [Tutte le chiavi nel
dettaglio](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/references/configuration.md).

| Chiave | Che cosa imposta | Se manca |
|---|---|---|
| `security_policy` | che cosa fa un design con un rilievo di sicurezza: `enforce` lo corregge, `report` lo elenca, `ignore` non lo cerca; una review li riporta con qualsiasi valore | `report` |
| `cost_context`, `visibility` | quanto pesano i minuti fatturati | letto dal repository, oppure un'assunzione dichiarata |
| `required_checks` | i controlli necessari per un merge | letti da GitHub |
| `platforms`, `integration_branch` | dove gira la pipeline, e verso quale branch puntano le pull request | letti dal repository |
| `scoping`, `safety_net` | come si scelgono i job in base ai percorsi modificati, e dove girano comunque quelli esclusi | ogni modifica esegue tutto |
| `branches` | ruolo, profondità della verifica e protezione di ciascun branch | un solo branch di integrazione |
| `branching` | il modello di branching | non si controllano il modello né che ogni branch dichiari una protezione; ciò che è dichiarato si controlla comunque |
| `gates`, `paths` | i controlli bloccanti e la mappa dei percorsi | senza gate: `map` fallisce; senza percorsi: ogni modifica esegue tutto |
| `pin_platform_actions` | come si fissa la versione delle action della piattaforma stessa: `sha` o `tag` | come fanno i workflow |

Con la variabile d'ambiente `HARNESS_TRACE_DIR` impostata sul percorso assoluto di una cartella, ogni esecuzione della
skill e dei suoi script aggiunge lì una riga a `ops-skills.jsonl`. Senza, non viene scritto nulla.

## Ingressi e uscite

- **File delle impostazioni**: `.ops-skills/delivery.md`, scritto dalla skill, vedi [Configurazione](#configuration).
- **Job di CI di altre skill**: `observability`, `environments`, `resilience` e `release-rollout` dichiarano i job dei
  loro controlli tra i `gates` di questo file delle impostazioni.
- **Workflow**: i file in `.github/workflows/`, con un rilevatore delle modifiche quando al repository serve.
- **Script dei controlli**: `.github/scripts/delivery_gates.py`, copiato dalla skill quando dichiara i gate.
- **Policy dei branch**: la guida per chi contribuisce, o una pagina per chi contribuisce quando la guida non c'è, e i
  passi per cambiare le impostazioni su GitHub.
- **[Controlli](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/references/checks.md)**. Exit 0 superato, 1 fallito, 2 non eseguito.

  | Controllo | Fallisce quando |
  |---|---|
  | `map` (`delivery-map`) | i gate, i percorsi e i branch dichiarati non corrispondono ai workflow |
  | `guard` (`gate-guard`) | una modifica allenta un gate o una protezione e tocca altro oltre al file delle impostazioni e ai workflow |
  | `protection` (`branch-protection`) | su un branch GitHub impone meno di quanto dichiarato; eseguilo a intervalli programmati |

- **Misure**: un report sulle esecuzioni recenti, per confrontare il prima e il dopo.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/skills/delivery/references/rules.md) da `OPS-D1` a `OPS-D23`, e un blocco finale che uno script può leggere.
  Legge l'intera pipeline, non solo l'ultima modifica, e non scrive nulla.
- **Ricognizione**: un report in forma fissa, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo, e PyYAML per i controlli.
- La GitHub CLI `gh`, con l'accesso già fatto, per misurare le esecuzioni e confrontare le protezioni. Senza, i
  guadagni sono stime e le protezioni non vengono confrontate.
- Facoltativo: [`zizmor`](https://docs.zizmor.sh/), uno scanner pubblico di workflow. Senza, gli attacchi si cercano
  solo leggendo.

## Limiti

- Misure e controlli funzionano solo su GitHub. Altrove le regole si applicano leggendo, e ogni guadagno è una stima.
- Nessuna protezione è in vigore finché una persona non la applica: la skill non cambia le impostazioni su GitHub.
- `guard` vede un gate o una protezione rimossi o allentati, non un job svuotato dei suoi step né un branch a cui è
  stata data una `verification` più leggera. Protegge solo se è a sua volta un controllo richiesto.
- `protection` non legge chi può aggirare un ruleset, e solo un amministratore può leggere la protezione classica di un
  branch.
- Non diagnostica perché una singola esecuzione è fallita, e non rivede la sicurezza del codice applicativo.

## Skill correlate

- **Si affianca a**: [`release-rollout`](/eng-skills/ops-skills/skills/release-rollout/): decide chi riceve per primo la versione, che cosa la ferma e come la si ritira.
- **Si affianca a**: [`environments`](/eng-skills/ops-skills/skills/environments/): decide dove gira il sistema e che cosa gli dà ciascun ambiente.
- **Si affianca a**: [`observability`](/eng-skills/ops-skills/skills/observability/): decide che cosa i servizi in funzione scrivono nei log e che cosa misurano.
- **Si affianca a**: [`resilience`](/eng-skills/ops-skills/skills/resilience/): decide che cosa succede quando qualcosa si guasta, e come si copiano i dati.
- **Si affianca a**: [`performance-engineering`](/eng-skills/ops-skills/skills/performance-engineering/): rende più veloce il sistema; di una pipeline lenta ci si occupa qui.
- **Si affianca a**: [`codebase-conventions`](/eng-skills/skills/codebase-conventions/), di `eng-skills`: scrive le
  convenzioni del codice, e lascia a questa skill i job della CI.
- **Forma precedente**: [`cicd-pipelines`](/eng-skills/skills/cicd-pipelines/): lo stesso metodo in `eng-skills`. Usa `delivery`: quando non ha un file delle impostazioni, un design o una decisione sui branch copia le impostazioni da `.eng-skills/cicd-pipelines.md` e lascia il file vecchio.
- **Revisore**: [`delivery-reviewer`](/eng-skills/ops-skills/agents/delivery-reviewer/): rivede la pipeline, i branch e le vie d'accesso per un esterno, in sola lettura.
