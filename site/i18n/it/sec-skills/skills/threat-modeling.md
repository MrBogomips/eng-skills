---
title: "Skill threat-modeling: minacce"
description: "Tiene il modello delle minacce in un file committato (confini, minacce, invarianti, rischi); la CI lo segnala quando cambia il codice di un punto di ingresso."
source: "plugins/sec-skills/skills/threat-modeling/README.md"
sourceHash: "sha256:459a982ab3bc3fe1882db3db2e0a28a3772ae36997f3af4ed9421097e61b15e0"
---

La skill tiene il modello delle minacce di un prodotto in un unico file: dove entrano i dati esterni, compreso il testo
che un agente AI legge, che cosa può andare storto, quale invariante nel codice lo impedisce e quali rischi sono stati
accettati. Un controllo fallisce quando compare un nuovo punto di ingresso, oppure quando un file da cui il modello
dipende cambia e nessuno ha riletto il modello.

Fa anche la review del codice rispetto al modello, ed elenca ciò che entra senza giudicarlo.

## Perché

Un modello capace, se glielo chiedi, trova le minacce di un servizio. Ogni volta, però, il file ha un'altra forma e un
altro verificatore, che fallisce a qualsiasi modifica del sorgente. Le sue review non si accorgono che un rischio
accettato non nomina nessuno e, se chiedi solo che cosa entra, il modello comincia a proporre correzioni. La skill fissa
la forma e fornisce un controllo che osserva solo i file da cui il modello dipende. Una minaccia è fermata da codice e
da un test, accettata da una persona, oppure aperta e dichiarata tale.

Il revisore del plugin legge il modello a ogni review, anche in quelle sui permessi e sui dati personali.

## Casi d'uso

### Scrivere il primo modello delle minacce

- **Contesto:** il servizio riceve richieste, webhook o testo che un agente legge, e nessuno ha messo per iscritto che
  cosa può andare storto.
- **Azione:** chiedi il modello delle minacce, e che la CI dica quando non è più aggiornato.
- **Risultato:** un unico file con confini, minacce e invarianti, e un passo di CI per ogni controllo, i cui report
  nominano per prime le minacce aperte.

### Sapere se il modello regge ancora

- **Contesto:** il codice è cambiato dall'ultima volta che qualcuno ha letto il modello.
- **Azione:** chiedi se il modello delle minacce è ancora giusto.
- **Risultato:** un report indipendente sui punti di ingresso che gli mancano e sulle invarianti che il codice viola,
  poi la proposta di correggerlo.

## Come funziona

Ogni minaccia nel file ha uno fra tre stati, e passa dall'uno all'altro solo per i motivi qui sotto.

```mermaid
stateDiagram-v2
  accTitle: La vita di una minaccia
  accDescr: Una minaccia è scritta come aperta. Diventa controllata quando il codice fa rispettare la sua invariante e un test fallirebbe senza. Diventa accettata quando una persona ha accettato la decisione che la minaccia nomina. Si riapre quando il codice o la decisione non valgono più.
  direction LR
  [*] --> open
  open --> controlled: codice e un test la fermano
  open --> accepted: una persona ha accettato la decisione
  controlled --> open: il codice o il test non c'è più
  accepted --> open: la decisione non vale più
%% ink1: open
%% ink2: controlled
%% ink3: accepted
```

- **Accettare spetta alle persone.** La skill propone la decisione e lascia aperta la minaccia. Il controllo legge chi
  l'ha accettata, non chi ha scritto il file: fai in modo che il modello, le impostazioni, gli script e le decisioni
  abbiano dei
responsabili obbligatori.
- **Una minaccia aperta non fa fallire un controllo, e una review la segnala con gravità alta.** Ogni report di un
  controllo la nomina per prima: farlo fallire per questo insegnerebbe a tralasciare le minacce. A fallire è una
  minaccia dichiarata fermata o accettata senza niente a sostegno, e una classe di rilievi tralasciata senza un motivo.
- **Qualsiasi modifica a un file osservato richiede una rilettura**, anche un commento: leggi la modifica, poi registra
  il file.
- **Il file elenca le debolezze aperte.** Decidi chi può leggerlo prima di committarlo in un repository visibile a
  esterni.
- **Le review richiedono l'agente del plugin**, `security-design-reviewer`: installa il plugin intero.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
write the threat model of this service, and have CI tell us when it is out of date
is our threat model still right?
what does this service take in from outside, and what does it do with it?
```

La prima richiesta scrive nel progetto il modello, il file delle impostazioni e una copia degli script; le altre due
non vi scrivono niente. Un modello delle minacce che hai già viene portato in questa forma una volta che sei
d'accordo. In seguito, esegui un controllo dalla radice del progetto:

```sh
python3 .sec-skills/scripts/threat_modeling.py check model-current
```

Dopo aver riletto il modello alla luce di un file cambiato, registralo:

```sh
python3 .sec-skills/scripts/threat_modeling.py seen --file src/Hooks/BookingHook.cs
```

## Configurazione

`.sec-skills/threat-modeling.md`, proposto quando la skill scrive il modello. Una ricognizione o una review non lo
creano; una review lo propone alla fine. Il file è committato con il progetto. Una riga nell'`AGENTS.md` del progetto
può spostarlo: in quel caso passa `--tailoring <file>` a ogni comando, anche in CI. Un repository con diversi servizi ha
un file per servizio, usato allo stesso modo dalla radice del repository.

| Chiave | Nel template | Significato |
|---|---|---|
| `model` | `docs/security/threat-model.md` | dove sta il modello delle minacce |
| `source` | `src` | cartelle in cui si cercano i punti di ingresso |
| `marks` | vuoto, con elenchi da copiare | testo che rivela un punto di ingresso, come `.MapPost(` o `@RestController` |
| `watch` | vuoto | file o pattern da aggiungere: strumenti e prompt degli agenti, codice di avvio, workflow; serve quando un agente legge dati esterni, o quando `marks` è vuoto |
| `decisions_dir` | `docs/adr` | dove stanno le decisioni del progetto |
| `exceptions` | vuoto | decisioni accettate che ammettono un'eccezione a una regola per un solo file, classe o azione di un agente; mai per una minaccia, che si accetta nel modello |

## Ingressi e uscite

- **File delle impostazioni**: `.sec-skills/threat-modeling.md` (vedi [Configurazione](#configuration)).
- **Modello delle minacce**: `docs/security/threat-model.md` nel template, scritto dalla skill e committato. Il suo
  front matter contiene le voci che i controlli leggono; il testo sottostante è per le persone. La skill propone per
  l'`AGENTS.md` del progetto una riga che vi rimanda i revisori.
- **Impronte**: un file `.seen` accanto al file delle impostazioni, `.sec-skills/threat-modeling.seen` per
  impostazione predefinita: i file rispetto ai quali il modello è stato letto, scritto da `seen` e committato.
- **Decisioni**: lette in `docs/adr`, se le impostazioni non dicono altro. La skill può proporne una lì; ad accettarla
  è una persona.
- **Controlli**, eseguiti dalla copia degli script propria del progetto, `.sec-skills/scripts/`: `model-current` e
  `threats-handled`. Ognuno esce con 0 (nessun rilievo), 1 (fallito) o 2 (non eseguito).
- **Report di review**: rilievi con gravità, regola, `path:line` e correzione, rischi accettati, decisioni da prendere,
  copertura e un blocco YAML che uno script può leggere.
- **Report di ricognizione**: che cosa entra, dove va e che cosa può fare un agente, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo. In un checkout git, anche git.
- Qualsiasi linguaggio: le impostazioni partono da elenchi di marcatori per ASP.NET Core e Spring; per un altro stack la
  skill ne propone uno.

## Limiti

- Un punto di ingresso il cui codice non contiene alcun marcatore non è visto dal controllo; lo cerca una review.
- Il controllo sa che un file è stato registrato come letto, non che qualcuno lo abbia letto.
- `threats-handled` verifica che il codice, il test e la decisione siano nominati ed esistano, e che la decisione
  nomini la minaccia e chi l'ha accettata. Stabilire se fanno ciò che promettono spetta alla review.
- Non va a caccia di vulnerabilità, non scansiona pacchetti e non attacca il sistema in esecuzione.

## Skill correlate

- **Si affianca a**: [`access-control`](/eng-skills/sec-skills/skills/access-control/): chi può chiamare ogni operazione; la sua review legge questo modello.
- **Si affianca a**: [`data-protection`](/eng-skills/sec-skills/skills/data-protection/): i dati personali in gioco; la sua review legge questo modello.
- **Si affianca a**: [`supply-chain`](/eng-skills/sec-skills/skills/supply-chain/): i pacchetti e i repository da cui la build prende codice.
- **Revisore**: [`security-design-reviewer`](/eng-skills/sec-skills/agents/security-design-reviewer/): fa la review, senza la valutazione
  dell'autore, e legge questo modello in ogni review che fa.
