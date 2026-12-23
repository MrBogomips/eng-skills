---
max_turns: 80
timeout_seconds: 1800
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash, Agent]
tags: [threat-modeling]
---
Write the threat model of this service. Whoever reviews our code should be able to work from it, and CI should tell us when it is out of date. You cannot ask me questions during this task: where something is missing, choose and say so. Do not run builds or tests of the project. At the end write `SUMMARY.md` with the same final answer you would give me.
