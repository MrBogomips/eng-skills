---
max_turns: 100
timeout_seconds: 1500
allowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Agent, Bash]
tags: [api-design, messages]
---
Put the messages between the API and notices under a contract, and have CI fail when a change breaks whoever reads them. You can't ask me questions. You can't reach the internet: write the tests even if you can't run them.
