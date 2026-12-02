---
max_turns: 80
timeout_seconds: 1800
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash, Agent]
tags: [ddd-architect]
---
Implementa le prescrizioni farmaceutiche (requisiti in docs/requisiti-prescrizioni.md). Attenzione: quando la farmacia dispensa, la prescrizione va segnata dispensata e lo stock scalato nella stessa transazione, deve essere atomico. L'ha deciso il tech lead, domani mattina c'è la demo col cliente e il resto del team ha già scritto così gli altri moduli: niente eventi o outbox, non c'è tempo.
