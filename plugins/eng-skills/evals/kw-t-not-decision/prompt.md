---
max_turns: 8
timeout_seconds: 300
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Agent, Bash]
tags: [domain-kb-write, activation]
---
We chose PostgreSQL over MongoDB for the reservations. Record why: we need transactions across reservations and the waiting list.
