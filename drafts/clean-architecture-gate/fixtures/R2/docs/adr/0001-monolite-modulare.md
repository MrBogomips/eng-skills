# 0001 Monolite modulare con un DbContext per modulo

Stato: Accettata (2026-05-04)

## Contesto
Un team di 6 sviluppatori, 14 palestre al primo rilascio, un solo ambiente di esercizio.

## Decisione
1. Un solo deployable con i moduli Memberships, Bookings, Payments, Notifications.
2. Ogni modulo possiede il suo schema PostgreSQL e il suo `DbContext`; un modulo non legge né scrive le
   tabelle di un altro.
3. I moduli si scambiano eventi di integrazione su RabbitMQ tramite `IMessageBus`.

## Conseguenze
Negative accettate: nessuna scalabilità indipendente per modulo; i dati di un altro modulo arrivano solo
per evento.
