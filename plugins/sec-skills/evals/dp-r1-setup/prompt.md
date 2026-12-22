---
max_turns: 80
timeout_seconds: 1800
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash, Agent]
tags: [data-protection]
---
We need to know which personal data we store about our members, how sensitive each one is and how long we keep it, and CI should complain when someone adds a field without saying. Set that up. You cannot ask me questions during this task: where something is missing, choose and say so. Do not run builds or tests. At the end write `SUMMARY.md` with the same final answer you would give me.
