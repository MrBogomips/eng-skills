# 0003 Query in proiezione sul DbContext di scrittura

Stato: Accettata (2026-04-15)

## Contesto
I volumi di lettura sono bassi (40 cliniche). Un read model separato con proiezioni asincrone costerebbe più
di quanto rende nel primo rilascio.

## Decisione
1. Il lato query non ha un read model separato: le query leggono dal `DbContext` di scrittura del modulo.
2. Ogni query usa `AsNoTracking()` e proietta direttamente in un DTO con `Select`; non carica aggregati
   né passa dai repository.

## Conseguenze
Negative accettate: query e modello di scrittura condividono lo schema; un cambio di schema tocca entrambi.

## Quando rivederla
Se una query supera 300 ms al 95° percentile.
