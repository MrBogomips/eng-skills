---
title: "Skill domain-kb-write: scrivere il dominio"
description: "Mette per iscritto ciò che si impara sul business in voci che persone, agenti e script ritrovano: un file Markdown per ogni significato."
source: "plugins/eng-skills/skills/domain-kb-write/README.md"
sourceHash: "sha256:9414d876cf7d6ffe86581c8ce12616fafb4c9829a654d0ff92f002d0295c00a0"
---

Mette per iscritto ciò che si impara sul business, in voci che persone, agenti e script ritrovano: un file per
ogni significato, in `docs/domain/`.

## Perché

Un modello capace distingue già una regola da un desiderio o da un numero di telefono. Senza una forma fissa
comincia un'unica lunga pagina, ogni volta con una forma diversa, mette lo stato del codice dentro le regole e
nasconde una scelta del business nel mezzo di una regola. Questa skill fissa la forma di una voce, che cosa resta
fuori e dove si segnala una contraddizione con il codice.

## Casi d'uso

### Appunti di una telefonata

- **Contesto:** qualcuno che conosce il business ha spiegato come funziona.
- **Azione:** chiedi di riportare gli appunti nella conoscenza di dominio.
- **Risultato:** voci aggiunte o corrette, un elenco di ciò che è stato lasciato fuori e perché, e i punti in cui il
  codice fa qualcos'altro.

### Avviare una base

- **Contesto:** tornano sempre le stesse domande su parole e regole.
- **Azione:** chiedi di avviare un glossario o una knowledge base del dominio.
- **Risultato:** alcune voci ricavate da ciò che i documenti e i nomi già dicono, e le domande a cui solo una persona
  può rispondere.

### È cambiata una regola

- **Contesto:** il business ha deciso qualcosa di nuovo.
- **Azione:** di' che cosa è cambiato.
- **Risultato:** la voce dice che cosa vale ora, il motivo è una voce a sé e il codice che non si adegua viene
  elencato.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
Add what the librarian told us in docs/notes/visit.md to the domain knowledge.
We keep asking what "overdue" means. Start a knowledge base of the domain.
Members can hold six loans now, not five. Correct the rule.
```

## Configurazione

Il file delle impostazioni è `.eng-skills/domain-kb-write.md`, o il percorso indicato dall'`AGENTS.md` / `CLAUDE.md`
del progetto. La skill lo crea al primo uso, con ciò che il progetto mostra. Il file è committato con il progetto. Le
sue chiavi stanno nel front matter YAML:

- `domain_dir`: la cartella delle voci, `docs/domain` quando manca;
- `contexts`: le parti del business in cui una stessa parola può significare due cose;
- `owner`: chi conferma ciò che il dominio dice;
- `language`: la lingua delle voci.

## Ingressi e uscite

- **Ingressi**: appunti, una conversazione, documenti, il progetto stesso.
- **Voci**: un file Markdown ciascuna in `docs/domain/`, con un tipo (`concept`, `rule`, `process`, `actor`,
  `business-choice`), un titolo, poche frasi e dei link. La forma completa è in [entry.md](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/skills/domain-kb-write/references/entry.md).
- **File delle impostazioni**: `.eng-skills/domain-kb-write.md`, vedi [Configurazione](#configuration).
- **Una riga in `AGENTS.md`** (o in `CLAUDE.md`), quando si avvia una base: dove si trova, e che una modifica a una
  regola ne cambia la voce nella stessa pull request.
- **Risposta**: le voci toccate, che cosa il codice fa in modo diverso, che cosa è stato lasciato fuori, che cosa
  deve confermare una persona.

## Requisiti

- Un modello di classe Sonnet o superiore.

## Limiti

- Non modifica il codice, a meno che tu non lo chieda.
- Non tiene la storia delle modifiche: quella sta nel repository.
- I fatti personali restano fuori dalle voci, ma non vengono tolti dagli appunti che le dai.
- La forma viene controllata leggendo. `filierai-hub check domain-kb` la controlla con uno script, nei progetti che
  lo usano.

## Skill correlate

- **Si affianca a**: [`domain-kb-read`](/eng-skills/skills/domain-kb-read/): risponde alle domande a partire dalle
  voci e le confronta con il codice.
- **Si affianca a**: [`adr`](/eng-skills/skills/adr/): quando è installata, registra le scelte su come è costruito il
  software.
- **Alternativa**: [`ddd-architect`](/eng-skills/skills/ddd-architect/): quando c'è da modellare il dominio.
