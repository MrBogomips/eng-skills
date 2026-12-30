---
title: "Skill design-simplifier: semplificare i design"
description: "Cerca ciò di cui un design può fare a meno prima che venga realizzato e mostra, requisito per requisito, che cosa continua a soddisfarlo."
source: "plugins/eng-skills/skills/design-simplifier/README.md"
sourceHash: "sha256:55a50587d1ae7282706a08ee3f7c20efc361d1cda22c36afa27859094d479acb"
---

Un revisore separato cerca ciò di cui un design può fare a meno: parti che nessun requisito richiede, parti più
grandi del carico che reggono, fatti tenuti in due posti, setup lunghi, file difficili da leggere. Il report
mostra, requisito per requisito, che cosa continua a soddisfarlo.

## Perché

Se gli chiedi di semplificare un design, un modello capace trova già la maggior parte delle parti superflue. Dice che
non si perde nulla ma non lo mostra, sorvola sui nomi di file che non dicono niente, e ogni risposta ha una forma
diversa. Questa skill aggiunge ciò che manca: una riga per ogni requisito con ciò che lo soddisfa dopo i tagli,
uno sguardo ai file così come li apre una persona o un agente, e un report fisso con regole e gravità.

## Casi d'uso

### Prima di realizzare

- **Contesto:** un design è finito ed è cresciuto mentre veniva scritto.
- **Azione:** chiedi che cosa si può togliere prima che il lavoro cominci.
- **Risultato:** i tagli, che cosa continua a soddisfare ogni requisito dopo averli fatti e i requisiti che nulla
  soddisfa.

### File che leggono gli agenti

- **Contesto:** un progetto tiene dati o documenti che un agente di programmazione legge, e ogni attività apre file
  troppo grandi.
- **Azione:** chiedi di rivedere la disposizione dei file.
- **Risultato:** i punti in cui un passo apre molto più di quanto gli serve, e una disposizione che segue il lavoro.

### Semplificare il design stesso

- **Contesto:** la review è fatta e sei d'accordo.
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

## Configurazione

Il file delle impostazioni è `.eng-skills/design-simplifier.md`, o il percorso indicato dall'`AGENTS.md` /
`CLAUDE.md` del progetto: dove stanno i requisiti, chi mantiene il sistema, quanto è grande, le parti che non si
discutono, quanto al massimo un agente dovrebbe aprire per un passo, la lingua del report. È facoltativo: la skill lo scrive
solo quando chiedi di conservare queste risposte. Il file è committato con il progetto.

## Ingressi e uscite

- **Design e requisiti**: file del progetto. Se i requisiti non sono scritti, la skill elenca quelli che ha capito,
  e il report lo dice.
- **Report**: rilievi con le [regole](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/design-simplifier/references/rules.md) `SIM-F1`, da `SIM-P1` a `SIM-P3`, `SIM-S1` e da `SIM-A1` a
  `SIM-A3`, gravità fisse, la tabella dei requisiti, le regole per cui vale un'eccezione, le decisioni aperte e un
  blocco finale che uno script può leggere. Una review non modifica alcun file del progetto.
- **Design semplificato**: "simplify" modifica i file del design senza una conferma a parte. Per vedere prima i
  tagli, chiedi una review.
- **Decisioni accettate**, quando il progetto le registra: una parte che una di esse richiede non viene segnalata
  come inutile. Una decisione che elenca una regola sotto `realizes` può farle eccezione nei casi che il suo testo
  ammette. Una decisione soltanto proposta non fa eccezione a nessuna regola.
- **File delle impostazioni**: `.eng-skills/design-simplifier.md`, facoltativo, vedi
  [Configurazione](#configuration).

## Requisiti

- Un modello di classe Sonnet o superiore.

## Limiti

- Lavora su design, specifiche, piani e disposizioni di file, non sul codice.
- Giudica leggendo: dimensioni e volumi vengono dai documenti e dai file, nulla viene misurato o eseguito.
- Non sceglie un'architettura, e non aggiunge nessuna parte se non sei d'accordo.

## Skill correlate

- **Si affianca a**: [`integration-design`](/eng-skills/skills/integration-design/): stabilisce come funziona uno
  scambio; se un componente è troppo grande per il suo carico lo decide questa skill.
- **Revisore**: [`simplicity-reviewer`](/eng-skills/agents/simplicity-reviewer/): rivede il design in sola lettura,
  in un contesto suo, senza la valutazione dell'autore.
