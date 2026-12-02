# 0002 Copia locale dello stato abbonamento in Bookings

Stato: Accettata (2026-05-20)

## Contesto
Per accettare una prenotazione Bookings deve sapere se il socio ha un abbonamento valido per la categoria
del corso e quanti ingressi gli restano. Una chiamata sincrona a Memberships a ogni prenotazione lega la
disponibilità dei due moduli.

## Decisione
Bookings mantiene `MembershipSnapshot`, aggiornata dall'evento `MembershipChanged`. Lo snapshot porta un
numero di versione; un evento con versione non superiore a quella salvata viene ignorato.

## Conseguenze
Negative accettate: per qualche secondo dopo un rinnovo lo snapshot può essere vecchio.
