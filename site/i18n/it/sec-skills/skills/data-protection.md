---
title: "Skill data-protection: dati personali"
description: "Censisce i dati personali memorizzati (classe, finalità, conservazione), verifica il censimento in CI e rivede che cosa si registra e si invia."
source: "plugins/sec-skills/skills/data-protection/README.md"
sourceHash: "sha256:6acec0872caf0bbc5e0b4031434c0746c3f72c6229158a7e2f6a3d273c86cefb"
---

Ogni campo del modello dei dati sta in un censimento nel repository: quelli personali con una classe, una finalità e un
tempo di conservazione, gli altri elencati come non personali. Un test del progetto fallisce quando un campo
memorizzato vi manca. La skill fa anche la review del trattamento dei dati personali rispetto a sette regole con gravità
fisse, o ne fa la ricognizione senza giudicare.

## Perché

Un modello capace, se glielo chiedi, trova i dati personali di un servizio, copie e colonne nascoste comprese. A
cambiare ogni volta è tutto il resto: dove sta l'elenco, la sua forma, la scala di sensibilità, un verificatore
riscritto da capo, le sezioni di una review. Se gli si chiede solo che cosa è memorizzato, comincia a proporre
correzioni. La skill fissa queste scelte, fornisce il test e lega ogni tempo di conservazione al codice che lo fa
rispettare. Le review vanno a un agente che non ha visto scrivere il codice.

## Come funziona

- **Le scelte restano tue.** La skill propone classi e tempi di conservazione, e annota quali nessuno ha confermato.
- **Non cancella niente.** Un tempo di conservazione senza codice che lo faccia rispettare resta un rilievo finché non
  fai scrivere quel codice: in CI blocca le pull request, quindi aggiungi lì `retention-enforced` quando i tempi sono
  a posto.
- **`census-complete` esegue il tuo codice.** Lancia il comando di test scritto nelle impostazioni: non eseguirlo su
  un branch che nessuno ha letto. Una review lo lascia fuori, a meno che tu non sia d'accordo.
- **Le review richiedono l'agente del plugin**, `security-design-reviewer`: installa il plugin intero.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
list the personal data we store and make CI complain when someone adds a field without saying what it is
review how this service handles personal data before we release it
which personal data does this service store, and where does it go?
```

Lancia un controllo dalla radice del progetto:

```sh
python3 .sec-skills/scripts/data_protection.py check census-values
```

`--root <folder>` controlla un solo servizio di un repository che ne contiene diversi; `--tailoring <file>` indica
impostazioni tenute altrove.

## Ingressi e uscite

- **Impostazioni**: `.sec-skills/data-protection.md` (vedi Configurazione).
- **Censimento**: `docs/security/personal-data.md` per impostazione predefinita: una riga per campo memorizzato, gli
  archivi che il modello non dichiara e chi riceve dati personali.
- **Test del censimento**: un test del tuo progetto che confronta il censimento con il modello dei dati, a partire da un
  template in C# o Java.
- **Controlli**, eseguiti dalla copia degli script propria del progetto, `.sec-skills/scripts/`: `census-values` e
  `retention-enforced`, per la CI; `census-complete`, che esegue solo il test del censimento, per l'uso in locale,
  perché la CI lo esegue già con gli altri test. Ognuno esce con 0 (nessun rilievo), 1 (fallito) o 2 (non eseguito).
- **Report di review**: rilievi con gravità, regola, `path:line` e correzione, eccezioni, decisioni da prendere,
  copertura e un blocco YAML che uno script può leggere.
- **Report di ricognizione**: che cosa è memorizzato, dove va, quanto a lungo resta e come è protetto, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo.
- Per il test del censimento: Entity Framework Core 8 o successivo con xUnit, oppure JPA con Hibernate 6, Spring Boot
  3 e JUnit 5; provato su .NET 10 e su Spring Boot 3.5 con Java 21. Per versioni precedenti il template va adattato.
  Con un altro strato dati la skill scrive lo stesso test su ciò che dichiara lo schema; se non c'è, l'elenco non viene
  controllato.

## Configurazione

`.sec-skills/data-protection.md`, creato al primo uso; una riga nell'`AGENTS.md` del progetto può spostarlo.

| Chiave | Predefinito | Significato |
|---|---|---|
| `census` | `docs/security/personal-data.md` | dove sta il censimento |
| `census_test`, `census_test_file` | nessuno | il comando che esegue solo il test del censimento, e il suo file |
| `classes` | `contact`, `private`, `restricted` | la scala; per ogni classe, se cifrarla e tracciarne gli accessi |
| `retention` | vuoto | tempi con un nome, con il codice che fa rispettare ciascuno e il relativo test |
| `decisions_dir` | `docs/adr` | dove stanno le decisioni del progetto |
| `exceptions` | vuoto | decisioni accettate che concedono una deroga a una regola per un campo, un tempo o una destinazione |

## Limiti

- Solo scelte tecniche: non dice se un progetto rispetta una legge, e non sceglie alcuna base giuridica.
- Il test vede ciò che il modello dei dati dichiara. Tabelle SQL semplici, file e cache si elencano a mano; ciò che le
  persone scrivono nei campi di testo libero non viene letto.
- `retention-enforced` verifica che il codice e il suo test siano nominati ed esistano. Se facciano ciò che promettono
  spetta alla review.
- Un'eccezione vale quando la sua decisione dice che è accettata; i controlli non verificano chi l'ha accettata.
  Richiedi la review dei responsabili su `.sec-skills/`, sul censimento e sulle decisioni.
- Non riguarda i segreti, le scansioni di vulnerabilità né i modelli delle minacce (`threat-modeling`).

## Skill correlate

- **Si abbina a**: [`access-control`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/access-control/README.md): chi può chiamare ogni operazione, dati personali compresi.
- **Si abbina a**: [`threat-modeling`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/threat-modeling/README.md): il modello che questa review legge per primo, quando il progetto ne ha uno.
