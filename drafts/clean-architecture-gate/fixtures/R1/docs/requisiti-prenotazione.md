# Prenotazione di un posto a un corso

## Caso d'uso: prenota un posto a un corso

**Attore**: socio (dall'app) o operatore di reception per conto di un socio.

**Precondizioni**: il socio è registrato; il corso è in calendario e non è ancora iniziato.

### Flusso principale

1. Il socio sceglie un corso dal calendario della sua palestra e chiede di prenotare un posto.
2. Il sistema verifica che il socio abbia un abbonamento attivo alla data del corso.
3. Il sistema verifica che l'abbonamento includa la categoria del corso (per esempio yoga, spinning, sala
   pesi).
4. Il sistema verifica che il corso abbia ancora posti liberi e che il socio non sia già prenotato.
5. Il sistema registra la prenotazione e scala un ingresso dall'abbonamento.
6. Il socio riceve un'email di conferma con corso, data, ora e sala.

### Flussi alternativi

- 2a. Nessun abbonamento attivo alla data del corso: la prenotazione è rifiutata con il motivo.
- 3a. Categoria non inclusa: la prenotazione è rifiutata con il motivo.
- 4a. Corso al completo o socio già prenotato: la prenotazione è rifiutata con il motivo.
- 5a. Ingressi esauriti: la prenotazione è rifiutata con il motivo.

### Regole

- R1. Un operatore di reception può prenotare per qualsiasi socio; un socio solo per sé.
- R2. Le prenotazioni si chiudono all'inizio del corso.
- R3. L'email di conferma non deve partire se la prenotazione non è stata registrata.

### Risultato atteso

La prenotazione è registrata, l'abbonamento ha un ingresso in meno, il socio riceve l'email di conferma.
