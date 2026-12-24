---
title: "Skill access-control: permessi"
description: "Esplicita chi può chiamare ogni operazione: un permesso per operazione, un inventario generato e un test di rifiuto, verificati in CI."
source: "plugins/sec-skills/skills/access-control/README.md"
sourceHash: "sha256:4da3594e5e92bc0fca51935efc557894f526b606bc8a6cefabf1de3e5d16e424"
---

Ogni operazione di un servizio dichiara quale permesso richiede, un inventario nel repository mostra chi può chiamare
che cosa, e per ogni permesso c'è un test in cui viene rifiutato. La CI fallisce quando una di queste cose smette di
essere vera. La skill fa anche la review del controllo degli accessi rispetto a otto regole con gravità fisse, e la
ricognizione di un servizio esistente senza giudicarlo.

## Perché

Senza la skill, un modello capace dichiara bene i permessi e scrive un test per ciascuno, ma non lascia un elenco di
chi può chiamare che cosa da confrontare con la modifica successiva, e lascia passare un permesso che nessuno testa.
Le sue review trovano la maggior parte dei problemi, ogni volta con sezioni diverse e gravità diverse, così che due
review non si possono confrontare. Se gli si chiede solo chi può chiamare che cosa, comincia a proporre correzioni. La
skill fissa queste scelte e affida le review a un agente che non ha visto scrivere il codice.

## Uso

Chiedi con parole tue; Claude Code sceglie la skill:

```text
every endpoint should say who can call it, and CI should fail when a new one doesn't
review the access control of this service before we release it
which operations does this service expose, and who can call each one?
```

L'impostazione iniziale chiede chi può fare che cosa dove i documenti del progetto non lo dicono: è una scelta tua,
non della skill.

## Ingressi e uscite

- **Impostazioni**: `.sec-skills/access-control.md`: protocollo, identity provider, modello dei permessi, regole sui
  dati e strato che le applica, dove stanno l'inventario e le decisioni, eccezioni accettate.
- **Inventario**: una riga per operazione con il suo permesso e i suoi ruoli, generato dal codice e committato.
- **Controlli**, eseguiti in CI dalla copia degli script propria del progetto: `declared-permissions`,
  `inventory-current`, `refusal-tests` e `role-map`. Ognuno esce con 0 (nessun rilievo), 1 (fallito) o 2 (non
  eseguito). Lascia `role-map` fuori dalla CI quando il modello dei permessi non è basato sui ruoli: in quel caso è
  sempre `not run`.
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
  che una libreria aggiunge a runtime possono sfuggire, ed è per questo che l'impostazione iniziale propone anche un
  test sull'elenco degli endpoint del framework stesso.
- Le route funzionali, FastEndpoints, le interfacce generate in fase di build e Spring in Kotlin sono segnalati come
  non letti. In ASP.NET Core un servizio gRPC, un hub o un endpoint GraphQL è un'unica operazione.
- Verificano che un test di rifiuto esista, non sia saltato e nomini un rifiuto. Non lo eseguono.
- Regole sui dati, validazione dei token e chiamate tra servizi spettano alla review, non ai controlli.
- Non è un penetration test né una scansione di vulnerabilità, e non riguarda i segreti, i dati personali
  (`data-protection`) o i modelli delle minacce (`threat-modeling`).

## Skill correlate

- **Si abbina a**: [`data-protection`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/data-protection/README.md): quali dati personali le operazioni memorizzano e restituiscono, e per quanto tempo restano.
- **Si abbina a**: [`threat-modeling`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/sec-skills/skills/threat-modeling/README.md): il modello che questa review legge per primo, quando il progetto ne ha uno.
