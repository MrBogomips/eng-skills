---
status: accepted
date: 2026-09-14
realizes: [TST-S2]
---

# 1. Tests that touch the database run on PostgreSQL

An in-memory database accepted two members on the last place of a firing, because it has no unique index on the table.

We test every handler and every query on PostgreSQL in a container, the version of production. No other database is used
in tests.

The tests of the handlers need Docker and take some seconds more.
