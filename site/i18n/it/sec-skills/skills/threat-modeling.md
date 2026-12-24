---
title: "Skill threat-modeling: minacce"
description: "Scrive e mantiene il modello delle minacce in un file committato (confini, minacce, invarianti, rischi) che la CI segnala a ogni nuovo ingresso."
source: "plugins/sec-skills/skills/threat-modeling/README.md"
sourceHash: "sha256:9f99222aa901ff4d85fbed00ce06bc84b8fdac0cff563466e0bdd4518c0396bc"
---

La skill tiene il modello delle minacce di un prodotto in un unico file: dove entrano i dati esterni, compreso il testo
che un agente AI legge, che cosa può andare storto, quale invariante nel codice lo impedisce e quali rischi sono stati
accettati. Un controllo fallisce quando compare un nuovo punto di ingresso, oppure quando un file da cui il modello
dipende cambia e nessuno ha riletto il modello.

Fa anche la review del codice rispetto al modello, ed elenca ciò che entra senza giudicarlo.

## Perché

Un modello capace, se glielo chiedi, trova le minacce di un servizio. Ogni volta, però, il file ha un'altra forma e un
altro verificatore, che fallisce a qualsiasi modifica del sorgente. Una review non si accorge che un rischio accettato
non nomina nessuno, e il modello, se gli chiedi solo che cosa entra, comincia a proporre correzioni. La skill fissa la forma e
fornisce un controllo che osserva solo i file da cui il modello dipende. Una minaccia è fermata da codice e da un test,
accettata da una persona, oppure aperta e dichiarata tale.

L'agente di review del plugin legge il modello a ogni review, anche in quelle sui permessi e sui dati personali.

## Come funziona

- **Accettare spetta alle persone.** La skill propone la decisione e lascia aperta la minaccia. Il controllo legge chi
  l'ha accettata, non chi ha scritto il file: richiedi dei responsabili per il modello, le impostazioni, gli script e
  le decisioni.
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

La prima esecuzione scrive nel progetto il modello, le impostazioni e una copia degli script. Un modello delle minacce
che hai già viene portato in questa forma dopo il tuo consenso. In seguito, lancia un controllo dalla radice del
progetto:

```sh
python3 .sec-skills/scripts/threat_modeling.py check model-current
```

Dopo aver riletto il modello alla luce di un file cambiato, registralo:

```sh
python3 .sec-skills/scripts/threat_modeling.py seen --file src/Hooks/BookingHook.cs
```

## Ingressi e uscite

- **Impostazioni**: `.sec-skills/threat-modeling.md` (vedi Configurazione).
- **Modello delle minacce**: `docs/security/threat-model.md` per impostazione predefinita. Il suo front matter contiene
  le voci che i controlli leggono; il testo sottostante è per le persone. La skill propone per l'`AGENTS.md` del
  progetto una riga che vi rimanda chi fa le review.
- **Impronte**: un file `.seen` accanto alle impostazioni, `.sec-skills/threat-modeling.seen` per impostazione
  predefinita: i file rispetto ai quali il modello è stato letto, scritto da `seen`.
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

## Configurazione

`.sec-skills/threat-modeling.md`, creato al primo uso. Una riga nell'`AGENTS.md` del progetto può spostarlo: in tal
caso passa `--tailoring <file>` a ogni comando, anche in CI. Un repository con diversi servizi ha un file per servizio,
usato allo stesso modo dalla radice del repository.

| Chiave | Nel template | Significato |
|---|---|---|
| `model` | `docs/security/threat-model.md` | dove sta il modello delle minacce |
| `source` | `src` | cartelle in cui si cercano i punti di ingresso |
| `marks` | vuoto, con elenchi da copiare | testo che rivela un punto di ingresso, come `.MapPost(` o `@RestController` |
| `watch` | vuoto | file o pattern da aggiungere: strumenti e prompt degli agenti, codice di avvio, workflow; serve quando un agente legge dati esterni, o quando `marks` è vuoto |
| `decisions_dir` | `docs/adr` | dove stanno le decisioni del progetto |
| `exceptions` | vuoto | decisioni accettate che concedono una deroga a una regola per un file, una classe o un'azione di un agente; mai per una minaccia, che si accetta nel modello |

## Limiti

- Un punto di ingresso il cui codice non contiene alcun marcatore non è visto dal controllo; lo cerca una review.
- Il controllo sa che un file è stato registrato come letto, non che qualcuno lo abbia letto.
- `threats-handled` verifica che il codice, il test e la decisione siano nominati ed esistano, e che la
  decisione nomini la minaccia e chi l'ha accettata. Se facciano ciò che
  promettono spetta alla review.
- Non va a caccia di vulnerabilità, non scansiona pacchetti e non attacca il sistema in esecuzione.

## Skill correlate

- **Si abbina a**: [`access-control`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/access-control/README.md): chi può chiamare ogni operazione; la sua review legge questo modello.
- **Si abbina a**: [`data-protection`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/data-protection/README.md): i dati personali in gioco; la sua review legge questo modello.
- **Si abbina a**: [`supply-chain`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/supply-chain/README.md): i pacchetti e i repository da cui la build prende codice.
