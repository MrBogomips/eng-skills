# 0001 Monolite modulare con un DbContext per modulo

Stato: Accettata (2026-03-02)

## Contesto
Team unico di 8 sviluppatori, primo rilascio in 9 mesi.

## Decisione
1. Un solo deployable con moduli Scheduling, Clinical, Pharmacy, Billing.
2. Ogni modulo possiede il suo schema e il suo `DbContext`; un modulo non mappa tabelle di un altro.
3. I moduli comunicano con eventi di integrazione sull'`IEventBus`.

## Conseguenze
Negative accettate: nessuna scalabilità indipendente per modulo.
