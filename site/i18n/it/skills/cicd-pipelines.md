---
title: "Skill cicd-pipelines: pipeline CI/CD"
description: "Progetta e ottimizza pipeline CI/CD, GitHub Actions per prima, per un feedback più rapido sulle pull request e meno minuti fatturati."
source: "plugins/eng-skills/skills/cicd-pipelines/README.md"
sourceHash: "sha256:faac085181a8f4d2dad3950819ed0f2190bba1de99ae4bcb5c80066ffc83e3f1"
---

**Questa skill si sposta** in `delivery`, nel plugin
[`ops-skills`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ops-skills/README.md). Resta qui almeno fino
alla 0.14, e la versione che la rimuoverà sarà annunciata nel changelog. La nuova si installa con
`/plugin install ops-skills@mrbogomips`; il suo script `migrate_tailoring.py` sposta il file di tailoring del progetto.

Progetta una nuova pipeline CI/CD od ottimizza una esistente, GitHub Actions per prima, puntando al tempo di
feedback sulle pull request e poi ai minuti fatturati. Ottieni una proposta di design con i suoi
compromessi, i workflow, una misura delle esecuzioni recenti quando il repository ha uno storico, e un audit
di sicurezza che segue la policy scelta dal progetto.

## Perché

Le pipeline diventano lente e costose in modi che una riscrittura veloce non coglie: un filtro sui percorsi
che non esegue nulla per una cartella che nessuno ha elencato, cache salvate da ogni pull request, guadagni
dichiarati senza una misura. La skill misura prima le esecuzioni reali, limita i job ai percorsi modificati
solo quando il repository ne ha bisogno ed esegue tutto sui percorsi sconosciuti, scrive le cache solo dal
branch di integrazione, stabilisce quanto è profonda la verifica su ogni branch (sempre la più completa prima di
una promozione in produzione), fa verificare alla corsa programmata solo ciò che è cambiato dal suo ultimo successo
e dice quando conviene riguardare la pipeline.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
We spend too many GitHub Actions minutes on this repo.
Set up CI/CD for this repo.
Review our GitHub Actions workflows for efficiency.
```

Al primo uso la skill registra le impostazioni del progetto e ti chiede una volta sola ciò che il repository
non mostra. Propone il design (quali modifiche eseguono quali job, i compromessi, il guadagno atteso) e
scrive i workflow dopo la tua approvazione. Quando non può chiederti nulla, la sua risposta contiene la
proposta insieme ai workflow scritti, e ogni scelta aperta è segnata come ipotesi.

## Ingressi e uscite

- **File di tailoring**: `.eng-skills/cicd-pipelines.md`, o il percorso indicato dall'`AGENTS.md` /
  `CLAUDE.md` del progetto, creato al primo uso: policy di sicurezza (`enforce`, `report` o `ignore`;
  `report` se non scegli), contesto dei costi, controlli richiesti, piattaforme, e il ruolo di ogni branch con la
  profondità della sua verifica. Vengono scritti solo i valori noti, come chiavi del front matter YAML del file;
  un file di una versione precedente viene riscritto in questa forma, con tutti i valori, la prossima volta che
  la skill scrive.
- **Metriche delle esecuzioni**: lo script incluso `ci_metrics.py` legge le esecuzioni recenti del
  repository (50 se non indicato altro) tramite `gh` e riporta le durate dei job, il tempo in coda, i minuti
  stimati dalle durate dei job, le esecuzioni duplicate e i job saltati in una pull request che sono falliti
  dopo il merge. Il report "prima" va nella proposta e nella descrizione della pull request o nel messaggio
  di commit, così una sessione successiva può confrontarsi con esso. La misura "dopo" rilancia lo script con
  le stesse opzioni, quando la nuova pipeline ha altrettante esecuzioni; fino ad allora ricevi il comando da
  lanciare più tardi.
- **Workflow**: i file nuovi o rivisti in `.github/workflows/`, e un rilevatore delle modifiche quando il
  repository ne ha bisogno.

## Requisiti

Python 3 per lo script delle metriche (solo libreria standard). La GitHub CLI `gh`, autenticata, per misurare
le esecuzioni; senza, il design si basa sulla lettura dei workflow e i guadagni sono indicati come stime.

## Limiti

- Le metriche delle esecuzioni vengono solo da GitHub: su un'altra piattaforma la skill applica le stesse
  regole, e ogni guadagno è una stima.
- Non diagnostica perché una certa esecuzione è fallita, e non fa la review di sicurezza del codice
  applicativo.
