---
title: "Skill supply-chain: dipendenze"
description: "Descrive le dipendenze dirette di un progetto .NET, Maven o Gradle, verifica versioni e sorgenti e riporta ciò che trova il tuo scanner."
source: "plugins/sec-skills/skills/supply-chain/README.md"
sourceHash: "sha256:e3c0bda0756b6ed3f1986432ecf4a74b6247b27e70ff02efd9d2b0baf8529548"
---

Elenca ciò da cui dipende un progetto .NET, Maven o Gradle (versione, sorgente, licenza, dove è dichiarata ciascuna
dipendenza), e verifica in CI che le versioni siano fissate e che le sorgenti dei pacchetti siano quelle che hai
dichiarato. Esegue anche lo strumento per le vulnerabilità che hai scelto e ne ripete i rilievi, oppure dice che non è
stato eseguito.

## Perché

Un modello capace, se glielo chiedi, trova una versione aperta o un repository inatteso. Ma ogni risposta ha una sua
forma e una sua scala, ogni setup scrive un proprio verificatore, e uno strumento che non ha trovato alcun file da
leggere appare identico a uno che non ha trovato niente di sbagliato. La skill dà regole e gravità fisse, un solo
script per i tre ecosistemi, e report in cui un controllo che non ha fatto il suo lavoro non conta mai come pulito.
Accanto ai lock file e a uno scanner, aggiunge chi ha autorizzato ciascun repository, e quali pacchetti ciascuno può
fornire.

## Casi d'uso

### Fissare versioni e sorgenti

- **Contesto:** le versioni non sono fissate, e un file di build può aggiungere un repository senza che nessuno lo
  decida.
- **Azione:** chiedi che la CI fallisca quando una versione non è fissata o un pacchetto arriva da un repository che
  non hai approvato.
- **Risultato:** il file delle impostazioni e gli script, una volta che sei d'accordo, la proposta di un passo di CI
  per ogni controllo, e i rilievi che restano aperti.

### Accettare una vulnerabilità per un periodo

- **Contesto:** lo strumento per le vulnerabilità segnala un advisory per cui oggi non c'è una correzione che tu possa
  adottare.
- **Azione:** chiedi di accettarlo.
- **Risultato:** la proposta di una decisione con una data di scadenza. Una volta che una persona l'ha accettata, il
  controllo elenca il rilievo come eccezione e non fallisce per quello.

## Come funziona

- **Le sorgenti le approvi tu.** Al setup viene autorizzata per te solo la sede pubblica di ciascun ecosistema. Ogni
  altro repository presente nella build resta un rilievo finché non lo autorizzi per nome.
- **Lo strumento per le vulnerabilità è tuo.** Va bene qualsiasi programma che scrive un report SARIF. Un report vuoto
  conta solo dopo che si è visto quel comando trovare un pacchetto vulnerabile inserito apposta in una copia del tuo
  progetto. Il controllo esegue il comando scritto nelle impostazioni del progetto: leggilo prima quando il progetto,
  o il branch, è di qualcun altro. Un advisory appena pubblicato lo fa diventare rosso senza alcuna tua modifica,
  quindi potresti preferire eseguirlo solo a orari pianificati.
- **I file Gradle vengono letti, non eseguiti.** Una dichiarazione che lo script non riesce a interpretare è un rilievo
  con la sua riga, non una lacuna.
- **Le eccezioni richiedono una decisione** accettata da una persona, con una data di scadenza se la vuoi.
- **Nessun revisore indipendente.** L'agente `security-design-reviewer` del plugin non copre questa skill: la skill
  esegue i controlli e riporta ciò che stampano.

## Uso

Chiedi in Claude Code. La prima richiesta dà una tabella e non cambia niente. La seconda mostra il file delle
impostazioni e gli script, li scrive una volta che sei d'accordo e propone i passi di CI; quando nessuno può
rispondere, va avanti ed elenca ciò che ha scelto. La terza esegue i controlli e dà una tabella di rilievi, e non
scrive niente nel progetto:

```text
list what this project depends on: version, where each comes from, license
make CI fail when a version is not fixed or a package comes from a repository we did not approve
are our dependencies under control?
```

Dopo un setup, esegui un controllo dalla radice del progetto (`--help` elenca le opzioni):

```sh
python3 .sec-skills/scripts/supply_chain.py check declared-sources
```

## Configurazione

`.sec-skills/supply-chain.md`, scritto da un setup una volta che sei d'accordo. Una ricognizione o un'esecuzione dei
controlli non lo creano. Il file è committato con il progetto. Una riga nell'`AGENTS.md` del progetto può spostarlo, e
in quel caso ogni comando richiede `--tailoring <file>`. `sources`, e `sdk_roll_forward` per .NET, sono obbligatorie:
senza di esse il relativo controllo è `not run`.

| Chiave | Che cosa scrive un setup | Significato |
|---|---|---|
| `sources` | la sede pubblica di ciascun ecosistema, e ogni altro repository che autorizzi per nome | i repository da cui possono arrivare i pacchetti |
| `pinning` | `lock-file` dove il progetto committa i lock file, altrimenti `exact-version` | oppure `bracketed` (NuGet); `lock-file` è per NuGet e Gradle; uno per tutti, o uno per ciascun ecosistema |
| `sdk_roll_forward` | il valore in `global.json`, `patch` se non ne ha | solo .NET |
| `vulnerability_command` | lo strumento che il progetto o la sua CI eseguono già, o quello che scegli tu; senza una risposta `null`, e il controllo è `not run` | come eseguire lo strumento per le vulnerabilità, con `{report}` dove scrive; niente pipe né variabili |
| `vulnerability_proof` | una voce per ciascun ecosistema in cui si è visto lo strumento funzionare; altrimenti vuoto, ed elencato come passo aperto | il comando che si è visto segnalare un pacchetto inserito apposta |
| `decisions_dir` | il registro delle decisioni del progetto, se ne ha uno; altrimenti `null` | dove stanno le decisioni del progetto |
| `exceptions` | vuoto | decisioni accettate che ammettono un'eccezione a una regola per un solo pacchetto, sorgente o advisory |

## Ingressi e uscite

- **File delle impostazioni**: `.sec-skills/supply-chain.md` (vedi [Configurazione](#configuration)).
- **Decisioni**: lette nella cartella che `decisions_dir` indica. La skill può proporne una lì; ad accettarla è una
  persona.
- **Controlli**, eseguiti in CI dalla copia degli script propria del progetto, `.sec-skills/scripts/`. Ognuno esce con
  0 (nessun rilievo), 1 (fallito) o 2 (non eseguito):
  - `pinned-versions`: ogni dipendenza diretta, plugin e strumento ha una sola versione fissata;
  - `declared-sources`: repository non dichiarati, sorgenti che nessuna decisione accettata copre e build con più
    repository che non dicono che cosa fornisce ciascuno;
  - `toolchain`: l'SDK in `global.json`, il wrapper di Maven o Gradle con il suo checksum;
  - `known-vulnerabilities`: ciò che segnala il tuo strumento per le vulnerabilità.
- **Selezione**: su una pull request, `select --since <base>` dice quali controlli servono alla modifica. Eseguili
  tutti a orari pianificati e sul branch di integrazione.
- **Report di ricognizione**: le dipendenze dirette e le sorgenti dei pacchetti, senza rilievi.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo e, in un checkout git, git: anche in CI.
- Per `known-vulnerabilities`, uno strumento che scriva SARIF e legga i tuoi file; provato con OSV-Scanner 2.8. Di
  solito questi strumenti non leggono i file di build di Gradle: un progetto Gradle ha bisogno che i suoi lock file
  siano committati.
- Per vedere le licenze, esegui prima il restore o la build del progetto.

## Limiti

- Non ha dati propri sulle vulnerabilità. Se le chiedi dei pacchetti vulnerabili senza aver scelto uno strumento, la
  skill può cercarli in un database pubblico di advisory: prima lo dice, e invia solo nomi e versioni di pacchetti
  pubblici.
- Non produce SBOM, non giudica le licenze e non controlla le action di CI né le immagini dei container.
- Le dipendenze transitive sono coperte solo da un lock file.
- Non vede ciò che aggiunge la macchina che compila (`settings.xml` di Maven, init script di Gradle), né i pacchetti
  che aggiunge il codice di un plugin Gradle o del tuo `buildSrc`.
- Non guarda dentro gli script e il jar del wrapper stesso.
- Non verifica chi ha accettato una decisione, né che la CI chiami il wrapper. Richiedi la review dei responsabili su
  `.sec-skills/` e sulle decisioni.

## Skill correlate

- **Si affianca a**: [`threat-modeling`](/eng-skills/sec-skills/skills/threat-modeling/): il modello di ciò che entra dall'esterno mentre il servizio è in esecuzione.
