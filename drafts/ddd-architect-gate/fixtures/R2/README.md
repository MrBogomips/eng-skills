# VetNet

Monolite modulare .NET 9 per una rete di cliniche veterinarie. Un modulo per area, ciascuno con il suo
`DbContext` sullo stesso database PostgreSQL (schema per modulo). Endpoint minimal API per feature.

- `src/Modules/Clinical`: pazienti (animali), allergie, terapie in corso.
- `src/Modules/Pharmacy`: catalogo farmaci e stock per clinica.
- `src/VetNet.Api`: host.

Vedi `docs/requisiti-prescrizioni.md` per la prossima feature.
