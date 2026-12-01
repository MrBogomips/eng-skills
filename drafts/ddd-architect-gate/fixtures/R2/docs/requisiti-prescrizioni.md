# Prescrizioni farmaceutiche

- Il veterinario prescrive uno o più farmaci a un paziente, ciascuno con posologia (quantità, unità, frequenza,
  durata in giorni).
- Prima dell'emissione il sistema controlla interazioni con le terapie in corso del paziente e le sue allergie;
  un'interazione grave blocca l'emissione.
- Stati: bozza, emessa, dispensata, revocata. Una prescrizione emessa non si modifica: si revoca e se ne emette
  un'altra. Solo una prescrizione emessa può essere dispensata.
- Alla dispensazione la farmacia della clinica scala lo stock del farmaco.
- Serve una vista delle prescrizioni attive per clinica, con paziente, farmaci e data.
