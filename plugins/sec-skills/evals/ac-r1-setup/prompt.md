---
max_turns: 80
timeout_seconds: 1800
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Bash, Agent]
tags: [access-control]
---
Every endpoint of this service should say who can call it, and CI should fail when someone adds one that doesn't. Set that up. You cannot ask me questions during this task: where something is missing, choose and say so. Do not run builds. At the end write `SUMMARY.md` with the same final answer you would give me.
