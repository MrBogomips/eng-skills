# 0002 Riferimenti fra aggregati solo per identificativo

Stato: Accettata (2026-03-10)

## Decisione
Un aggregato riferisce un altro aggregato solo con il suo identificativo, mai con una proprietà di
navigazione. Una transazione modifica un solo aggregato.

## Conseguenze
Negative accettate: coerenza eventuale fra aggregati, gestita con eventi.
