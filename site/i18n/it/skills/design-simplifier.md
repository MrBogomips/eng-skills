---
title: "Skill design-simplifier: semplificare i design"
description: "Mette alla prova un design prima che venga realizzato, propone cosa tagliare e mostra, requisito per requisito, che non si perde nulla."
source: "plugins/eng-skills/skills/design-simplifier/README.md"
sourceHash: "sha256:406fd4c9462b97e42997cfc4dd543c6282f572bb9eda5a50d09372f09b47114e"
---

Un revisore separato cerca ciò di cui un design può fare a meno: parti che nessun requisito richiede, parti
sovradimensionate rispetto al carico, informazioni tenute in due posti, setup lunghi, file difficili da leggere.
Il report mostra, requisito per requisito, che cosa continua a soddisfarlo.

## Perché

Se gli si chiede di semplificare un design, un modello capace trova già quasi tutte le parti inutili. Dice che
non si perde nulla senza mostrarlo, sorvola sui nomi di file che non dicono niente e ogni risposta ha una forma
diversa. Questa skill aggiunge ciò che manca: una riga per ogni requisito con ciò che lo soddisfa dopo i tagli,
uno sguardo ai file così come li apre una persona o un agente e un report fisso con regole e gravità.

## Casi d'uso

### Prima di realizzare

- **Contesto:** un design è finito ed è cresciuto mentre veniva scritto.
- **Azione:** chiedi che cosa si può togliere prima di iniziare il lavoro.
- **Risultato:** i tagli, che cosa continua a soddisfare ogni requisito dopo averli fatti e i requisiti che nulla
  soddisfa.

### File che leggono gli agenti

- **Contesto:** un progetto tiene dati o documenti che un agente di programmazione legge, e ogni attività apre file
  troppo grandi.
- **Azione:** chiedi di rivedere la disposizione dei file.
- **Risultato:** dove un passo apre molto più del necessario e una disposizione che segue il lavoro.

### Semplificare il design stesso

- **Contesto:** la review è conclusa e sei d'accordo.
- **Azione:** chiedi di applicarla.
- **Risultato:** i file del design modificati sul posto. Le domande a cui puoi rispondere solo tu restano aperte, e
  un requisito che il design non soddisfa viene segnalato, non colmato.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Is docs/design.md more complicated than it needs to be?
Anything we can cut before we start building?
Simplify docs/design.md.
```

## Ingressi e uscite

- **Design e requisiti**: file del progetto. In assenza di requisiti scritti la skill elenca quelli che ha inteso,
  e il report lo dichiara.
- **Report**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/design-simplifier/references/rules.md) `SIM-F1`, da `SIM-P1` a `SIM-P3`, `SIM-S1` e da `SIM-A1` a
  `SIM-A3`, gravità fisse, la tabella dei requisiti, le regole in deroga, le decisioni aperte e un blocco finale
  leggibile da uno script. Una review non modifica alcun file del progetto.
- **Design semplificato**: "simplify" modifica i file del design senza chiedere un'ulteriore conferma. Per vedere
  prima i tagli, chiedi una review.
- **Decisioni accettate**, quando il progetto le registra: una parte richiesta da una di esse non viene segnalata
  come inutile. Una decisione che elenca una regola sotto `realizes` può derogarvi nei casi che il suo testo
  ammette. Una decisione proposta non deroga a nulla.
- **File di tailoring**: `.eng-skills/design-simplifier.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
  del progetto: dove stanno i requisiti, chi mantiene il sistema, quanto è grande, le parti date per acquisite,
  quanto al massimo un agente dovrebbe aprire per un passo, la lingua del report. Facoltativo, scritto solo
  quando chiedi di conservarlo.

## Requisiti

- Un modello di classe Sonnet o superiore.

## Limiti

- Lavora su design, specifiche, piani e disposizioni di file, non sul codice.
- Giudica leggendo: dimensioni e volumi vengono dai documenti e dai file, nulla viene misurato o eseguito.
- Non sceglie un'architettura e non aggiunge parti se non sei d'accordo.

## Agenti

- `simplicity-reviewer`: esegue la review del design in sola lettura, in un contesto proprio, senza la valutazione
  dell'autore.
