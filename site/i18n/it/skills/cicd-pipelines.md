---
title: "Skill cicd-pipelines: pipeline CI/CD"
description: "Progetta e ottimizza pipeline CI/CD, GitHub Actions per prima, per un feedback più rapido sulle pull request e meno minuti fatturati."
source: "plugins/eng-skills/skills/cicd-pipelines/README.md"
sourceHash: "sha256:5f811d741ebe476694dc9876147a6e79b3737a9877cb89d88d258dc5f708100b"
---

Progetta una nuova pipeline CI/CD od ottimizza una esistente, GitHub Actions per prima, puntando al tempo di feedback
sulle pull request e poi ai minuti fatturati. Ottieni una proposta di design con i suoi compromessi, i workflow, una
misura delle esecuzioni recenti quando il repository ha uno storico, e un audit di sicurezza che segue la policy scelta
dal tuo progetto.

**Questa skill si sposta** in [`delivery`](/eng-skills/ops-skills/skills/delivery/), nel plugin `ops-skills`. Il
changelog annuncerà la versione che la toglie da qui. Installa quella nuova con `/plugin install ops-skills@mrbogomips`.
Quando `delivery` non ha un file delle impostazioni, un design o una decisione sui branch copia le impostazioni del
progetto da `.eng-skills/cicd-pipelines.md` a `.ops-skills/delivery.md`, e lascia il file vecchio.

## Perché

Le pipeline diventano lente e costose in modi che una riscrittura veloce non coglie: un filtro sui percorsi che non
esegue niente per una cartella che nessuno ha elencato, cache salvate da ogni pull request, guadagni dichiarati senza
una misura. La skill misura prima le esecuzioni reali, limita i job ai percorsi modificati solo quando il repository ne
ha bisogno ed esegue tutto sui percorsi sconosciuti, scrive le cache solo dal branch di integrazione, stabilisce quanto
è profonda la verifica su ogni branch (sempre la più completa prima di una promozione in produzione), fa verificare
all'esecuzione pianificata solo ciò che è cambiato dal suo ultimo successo e dice quando conviene riguardare la
pipeline.

## Casi d'uso

### Spendere meno minuti

- **Contesto:** ogni job è eseguito a ogni modifica, e i minuti finiscono.
- **Azione:** chiedi di ridurli.
- **Risultato:** una misura delle esecuzioni recenti, una proposta con i compromessi e il guadagno atteso, e i workflow
  una volta che approvi.

### Partire da zero

- **Contesto:** un repository non ha una pipeline.
- **Azione:** chiedi di impostare la CI/CD.
- **Risultato:** una proposta di quali modifiche eseguono quali job e di quanto a fondo è verificato ogni branch, poi i
  workflow. Un servizio singolo non riceve alcun rilevatore delle modifiche.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We spend too many GitHub Actions minutes on this repo.
Set up CI/CD for this repo.
Review our GitHub Actions workflows for efficiency.
```

Al primo uso la skill registra le impostazioni del progetto e ti chiede una volta sola ciò che il repository non
mostra. Propone il design (quali modifiche eseguono quali job, i compromessi, il guadagno atteso) e scrive i workflow
una volta che approvi. Quando non può chiederti niente, la sua risposta contiene la proposta insieme ai workflow che ha
scritto, e ogni scelta aperta è segnata come assunzione.

## Configurazione

Il file delle impostazioni è `.eng-skills/cicd-pipelines.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md` del
progetto. La skill lo crea ogni volta che manca, anche in una review. Il file è committato con il progetto. Contiene la
policy di sicurezza (`enforce`, `report` o `ignore`; `report` se non scegli), il contesto dei costi, i controlli
richiesti, le piattaforme, e il ruolo di ogni branch con la profondità della sua verifica. [Ogni chiave in
dettaglio](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/cicd-pipelines/references/configuration.md).

Vengono scritti solo i valori noti, come chiavi del front matter YAML del file. Un file di una versione precedente
viene riscritto in questa forma, con tutti i valori conservati, la prossima volta che la skill scrive la pipeline; una
review si limita a proporlo.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/cicd-pipelines.md`, vedi [Configurazione](#configuration).
- **Metriche delle esecuzioni**: lo script incluso `ci_metrics.py` legge le esecuzioni recenti del repository (50 per
  impostazione predefinita) tramite `gh` e riporta le durate dei job, il tempo in coda, i minuti stimati dalle durate
  dei job, le esecuzioni duplicate e i job saltati in una pull request che sono falliti dopo il merge. Il report
  "prima" va nella proposta e nella descrizione della pull request o nel messaggio di commit, così una sessione
  successiva può fare il confronto. La misura "dopo" riesegue lo script con le stesse opzioni, quando la nuova pipeline
  ha altrettante esecuzioni; fino ad allora ricevi il comando da eseguire più tardi.
- **Workflow**: i file nuovi o rivisti in `.github/workflows/`, e un rilevatore delle modifiche quando il repository ne
  ha bisogno.

## Requisiti

Python 3.9 o successivo per lo script delle metriche (solo libreria standard). La GitHub CLI `gh`, autenticata, per
misurare le esecuzioni; senza, il design si basa sulla lettura dei workflow, e i guadagni sono indicati come stime.

## Limiti

- Le metriche delle esecuzioni vengono solo da GitHub: su un'altra piattaforma la skill applica le stesse regole, e
  ogni guadagno è una stima.
- Non diagnostica perché una certa esecuzione è fallita, e non fa la review di sicurezza del codice applicativo.

## Skill correlate

- **Passa a**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): la skill che prende il posto di questa.
  Copre anche branch, protezioni e approvazioni.
- **Si affianca a**: [`codebase-conventions`](/eng-skills/skills/codebase-conventions/): scrive le convenzioni, e lascia alla pipeline
  i job di CI che le controllano.
