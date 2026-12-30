---
title: "Skill access-control: permessi"
description: "Esplicita chi può chiamare ogni operazione: un permesso per operazione, un inventario generato e un test di rifiuto, verificati in CI."
source: "plugins/sec-skills/skills/access-control/README.md"
sourceHash: "sha256:98364290b71e0d738065bbda34f4e501f33a00d8f731d5cba0b8acd5a95fd91e"
---

Ogni operazione di un servizio dichiara quale permesso richiede, un inventario committato mostra chi può chiamare che
cosa, e per ogni permesso c'è un test in cui viene rifiutato. La CI fallisce quando una di queste cose smette di essere
vera. La skill fa anche la review del controllo degli accessi rispetto a otto regole con gravità fisse, e la
ricognizione di un servizio esistente senza giudicarlo.

## Perché

Senza la skill, un modello capace dichiara bene i permessi e li testa, ma non lascia un elenco di chi può chiamare che
cosa da confrontare con la modifica successiva, né qualcosa che fermi un permesso aggiunto dopo senza test.
Le sue review trovano la maggior parte dei problemi, ogni volta con sezioni diverse e gravità diverse, così che due
review non si possono confrontare. Se gli chiedi solo chi può chiamare che cosa, comincia a proporre correzioni. La
skill fissa queste scelte e affida le review a un agente che non ha visto scrivere il codice.

## Casi d'uso

### Fermare gli endpoint che non nominano un permesso

- **Contesto:** arrivano nuovi endpoint sul branch principale e nessuno si accorge che qualsiasi utente autenticato
  può chiamarli.
- **Azione:** chiedi che ogni endpoint dica chi può chiamarlo, e che la CI fallisca quando uno non lo dice.
- **Risultato:** un permesso su ogni operazione, un test di rifiuto per ogni permesso, l'inventario, e la proposta di
  un passo di CI per ogni controllo.

### Rivedere gli accessi prima di un rilascio

- **Contesto:** il servizio sta per uscire, e nessuno ha letto il suo controllo degli accessi nell'insieme.
- **Azione:** chiedi una review.
- **Risultato:** il report di un agente indipendente, con gravità fisse, il punto e la correzione. Nel progetto non
  cambia niente.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
every endpoint should say who can call it, and CI should fail when a new one doesn't
review the access control of this service before we release it
which operations does this service expose, and who can call each one?
```

Un setup chiede chi può fare che cosa dove i documenti del progetto non lo dicono: è una scelta tua, non della skill.
Prima di scrivere i nuovi file e la modifica alla CI te li mostra, a meno che tu non li abbia chiesti espressamente.

Dopo un setup, esegui un controllo dalla radice del progetto, oppure riscrivi l'inventario dopo una modifica che hai
voluto:

```sh
python3 .sec-skills/scripts/access_control.py check declared-permissions
python3 .sec-skills/scripts/access_control.py inventory --write
```

## Configurazione

`.sec-skills/access-control.md`, proposto da un setup. Una ricognizione o una review non lo creano; una review lo
propone alla fine. Il file è committato con il progetto. Una riga nell'`AGENTS.md` del progetto può spostarlo: in quel
caso passa `--tailoring <file>` a ogni comando, anche in CI. Una scelta che nessuno può ancora fare è `null`.

| Chiave | Nel template | Significato |
|---|---|---|
| `protocol` | `oidc` | oppure `saml`, `own-credentials` |
| `identity_provider` | `self-hosted` | oppure `cloud-managed`, `own-implementation` |
| `permission_model` | `role-based` | oppure `attribute-based`, `relationship-based` |
| `data_rules_layer` | `application` | l'unico livello che applica le regole sui dati; oppure `endpoint`, `persistence`, `database` |
| `data_rules` | vuoto | quali record un chiamante può raggiungere, e i ruoli che non hanno questo limite |
| `service_calls` | `none` | come si autenticano gli altri servizi: `client-credentials`, `token-exchange` o `mutual-tls` |
| `inventory` | `docs/security/access-inventory.md` | dove sta l'inventario |
| `decisions_dir` | `docs/adr` | dove stanno le decisioni del progetto |
| `patterns_dir` | `docs/security/patterns` | il codice di riferimento del progetto per ogni pattern che ha adottato |
| `refusal_tag` | `refuses` | il tag che, insieme a un permesso, ne contrassegna il test di rifiuto |
| `refusal_assertions` | vuoto | le asserzioni proprie del progetto che significano "rifiutato" |
| `permission_markers` | vuoto | gli attributi, le annotazioni o i metodi propri del progetto che nominano un permesso |
| `source_dirs` | vuoto | cartelle con il codice di produzione; vuoto significa tutto tranne i test |
| `test_dirs` | vuoto | cartelle con i test; vuoto significa le cartelle di nome `test`, `tests` o `*Tests` |
| `roles` | vuoto | chi ha ciascun permesso, quando il codice non lo dice |
| `exceptions` | vuoto | decisioni accettate che ammettono un'eccezione a una regola per un solo soggetto |

## Ingressi e uscite

- **File delle impostazioni**: `.sec-skills/access-control.md` (vedi [Configurazione](#configuration)).
- **Inventario**: `docs/security/access-inventory.md` nel template. Una riga per operazione con il suo permesso e i
  suoi ruoli, generato dal codice da `inventory --write` e committato.
- **Test di rifiuto**: uno per permesso, scritti dalla skill fra i test del progetto.
- **Riferimenti dei pattern**: `docs/security/patterns/<pattern>.md` nel template, ciascuno con il rimando al codice
  che gli altri dovrebbero seguire. Li propone la skill.
- **Decisioni**: lette in `docs/adr`, se le impostazioni non dicono altro. La skill può proporne una lì; ad accettarla
  è una persona.
- **Controlli**, eseguiti in CI dalla copia degli script propria del progetto, `.sec-skills/scripts/`:
  `declared-permissions`, `inventory-current`, `refusal-tests` e `role-map`. Ognuno esce con 0 (nessun rilievo), 1
  (fallito) o 2 (non eseguito). Lascia `role-map` fuori dalla CI quando il modello dei permessi non è basato sui
  ruoli: in quel caso è sempre `not run`.
- **Report di review**: rilievi con gravità, regola, `path:line` e correzione, eccezioni, decisioni da prendere,
  copertura e un blocco YAML che uno script può leggere.
- **Report di ricognizione**: una riga per operazione, nessun rilievo.

## Requisiti

- Un modello di classe Sonnet o superiore.
- Python 3.9 o successivo. Nessuna build e nessuna rete.
- ASP.NET Core in C# (minimal API e controller) oppure Spring in Java (controller annotati e una sola catena di filtri
  di sicurezza).

## Limiti

- I controlli leggono il testo del sorgente. Ciò che riconoscono e non riescono a risolvere è un rilievo; gli endpoint
  che una libreria aggiunge a runtime possono sfuggire, ed è per questo che un setup propone anche un test sull'elenco
  degli endpoint del framework stesso.
- Le route funzionali, FastEndpoints, le interfacce generate in fase di build e Spring in Kotlin sono segnalati come
  non letti. In ASP.NET Core un servizio gRPC, un hub o un endpoint GraphQL è un'unica operazione.
- Verificano che un test di rifiuto esista, non sia saltato e nomini un rifiuto. Non lo eseguono.
- Regole sui dati, validazione dei token e chiamate tra servizi spettano alla review, non ai controlli.
- Non è un penetration test né una scansione di vulnerabilità, e non riguarda i segreti, i dati personali
  (`data-protection`) o i modelli delle minacce (`threat-modeling`).

## Skill correlate

- **Si affianca a**: [`data-protection`](/eng-skills/sec-skills/skills/data-protection/): quali dati personali le operazioni memorizzano e restituiscono, e per quanto tempo restano.
- **Si affianca a**: [`threat-modeling`](/eng-skills/sec-skills/skills/threat-modeling/): il modello che questa review legge per primo, quando il progetto ne ha uno.
- **Si affianca a**: [`clean-architecture`](/eng-skills/skills/clean-architecture/): in quale punto del livello
  applicativo si fa rispettare un permesso o una regola sui dati, quando il progetto usa quella skill.
- **Revisore**: [`security-design-reviewer`](/eng-skills/sec-skills/agents/security-design-reviewer/): fa la review, senza la valutazione
  dell'autore.
