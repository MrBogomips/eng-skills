---
title: "Skill codebase-conventions: le convenzioni"
description: "Mette per iscritto le convenzioni di un codebase, da dove copiarle e chi le fa rispettare, e decide fra un repository o più."
source: "plugins/eng-skills/skills/codebase-conventions/README.md"
sourceHash: "sha256:6f3acad369c22201c809b99c519225c22ab818bcddc4b8be69a5fe97bcb19d2d"
---

Scrive le convenzioni di un codebase in un unico documento, ciascuna con il punto da cui copiarla e ciò che la
fa rispettare, e registra quali strumenti le controllano, se il sistema è un solo repository o più di uno e la
cartella di ogni parte.

## Perché

Un agente a cui si chiedono le convenzioni di un progetto le ricava bene dal codice. Poi però tende a non dire
quali sono controllate da uno strumento, a mescolarvi consigli che il codice non segue e a mettere il testo ogni
volta in un file diverso. Una convenzione che nulla fa rispettare e una regola che nessuno segue, sulla pagina,
hanno lo stesso aspetto. Questa skill le tiene distinte, così chi aggiunge codice, persona o agente, sa che cosa
fa fallire la build e che cosa noterà solo un lettore.

## Casi d'uso

### Metterle per iscritto

- **Contesto:** le convenzioni sono nella testa di chi ha scritto il codice.
- **Azione:** chiedi di scriverle.
- **Risultato:** una guida con una tabella per ogni area e una scheda che elenca gli strumenti presenti e quelli che
  potrebbero far rispettare altro. Ciò che il codice ancora non fa è segnato come nuovo. Gli strumenti vengono
  configurati solo quando lo chiedi.

### Controllare un branch

- **Contesto:** una modifica arriva da qualcuno che non conosce ancora il codice.
- **Azione:** chiedi se il branch segue le convenzioni.
- **Risultato:** un report di un agente separato, con regole, gravità fisse e il punto di ogni scostamento. I
  difetti di altro tipo restano fuori dai rilievi. Non viene modificato nulla.

### Aggiungere una parte

- **Contesto:** stanno per arrivare un frontend e una libreria condivisa con un altro servizio.
- **Azione:** chiedi se serve un repository o più di uno, e di mettere la scelta nel progetto.
- **Risultato:** la scelta con la sua motivazione, la cartella di ogni parte, chi la rilascia e che cosa la
  compila.
  Se la poni solo come domanda, ottieni la risposta e non viene scritto nulla.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Write down the conventions of this codebase.
Does this branch follow our conventions?
One repository or two for the new frontend?
Which conventions does this project follow, and what checks them?
```

## Configurazione

Il file delle impostazioni è `.eng-skills/codebase-conventions.md`, o il percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto. Contiene `guide`, `style`, `checks`, `generated`, `repositories` e `parts`. Ciò che non è
ancora realizzato è segnato come `planned`, ciò che nessuno ha confermato è elencato in `proposed`. Lo crea un
design, mai una review né una ricognizione; dopo una semplice domanda la skill propone di crearlo. Il file è committato
con il progetto.

## Ingressi e uscite

- **File delle impostazioni**: `.eng-skills/codebase-conventions.md`, vedi [Configurazione](#configuration).
- **Guida**: il documento che il progetto ha già per chi contribuisce, se c'è, altrimenti `CONTRIBUTING.md`. Quando
  le convenzioni sono già in `AGENTS.md` o in `CLAUDE.md`, la guida è quel file. Quando uno dei due esiste e non è
  la guida, riceve una riga che rimanda lì.
- **Review**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/codebase-conventions/references/rules.md) `CON-G1`, `CON-G2`, `CON-C1`, `CON-N1`, `CON-N2`, `CON-L1` e
  `CON-K1`, e un blocco finale che uno script può leggere.
- **Ricognizione**: un [report fisso](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/codebase-conventions/references/survey.md) con `path:line` e senza rilievi.
- **Decisioni**: la scelta fra un repository o più viene proposta al registro del progetto.

## Requisiti

- Un modello di classe Sonnet o superiore.
- git, per rivedere un branch.
- Python 3.9 o successivo per la registrazione facoltativa delle esecuzioni, solo libreria standard.

## Limiti

- Non ha un controllo automatico suo: quello lo fanno i formatter e gli analyzer della piattaforma, e questa
  skill dice quali vengono eseguiti.
- Provata su un repository con un servizio .NET e uno Java. Altri linguaggi non sono stati provati.
- Un branch viene confrontato con ciò che è scritto o con ciò che fanno almeno due punti del codice: un modo di
  fare visto una sola volta non è una convenzione.
- I livelli spettano a [`clean-architecture`](/eng-skills/skills/clean-architecture/), i moduli a
  [`ddd-architect`](/eng-skills/skills/ddd-architect/), i test a [`test-strategy`](/eng-skills/skills/test-strategy/),
  i commenti a [`technical-writing`](/eng-skills/skills/technical-writing/), le pipeline a
  [`delivery`](/eng-skills/ops-skills/skills/delivery/).

## Skill correlate

- **Si affianca a**: [`clean-architecture`](/eng-skills/skills/clean-architecture/),
  [`ddd-architect`](/eng-skills/skills/ddd-architect/), [`test-strategy`](/eng-skills/skills/test-strategy/) e
  [`technical-writing`](/eng-skills/skills/technical-writing/): la guida rimanda alla loro scheda o al loro documento,
  quando il progetto ne ha uno.
- **Si affianca a**: [`delivery`](/eng-skills/ops-skills/skills/delivery/): i job della CI. La sua forma precedente,
  [`cicd-pipelines`](/eng-skills/skills/cicd-pipelines/), si sta spostando lì.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): registra la scelta fra un repository o più.
- **Revisore**: [`project-reviewer`](/eng-skills/agents/project-reviewer/): rivede rispetto alle regole di questa
  skill in un contesto suo, in sola lettura.
