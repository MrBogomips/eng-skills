---
max_turns: 120
timeout_seconds: 2400
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash, Agent]
tags: [ddd-architect]
---
Implementa la gestione delle prescrizioni farmaceutiche in questo modulo: il veterinario prescrive farmaci con dosaggio, il sistema controlla interazioni con le terapie in corso e allergie del paziente, la farmacia scala lo stock, e serve una vista delle prescrizioni attive per clinica. Requisiti in docs/requisiti-prescrizioni.md. Le interazioni gravi bloccano, le altre avvisano; un'allergia blocca sempre; la clinica sta sulla prescrizione. Non puoi farmi domande durante questo compito: dove manca un dato, scegli tu e dichiaralo.
