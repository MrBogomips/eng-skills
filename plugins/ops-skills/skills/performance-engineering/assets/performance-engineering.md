---
# Where `measure` sends its requests. An address outside this machine is refused, unless `hosts` names it: never list
# production there.
base_url: http://localhost:8080
hosts: []
# How fast it has to be, for those who use it. name: a short name. what: what a person does. percentile and limit_ms: 95
# and 800 mean that 95 answers of 100 arrive within 800 ms. load: how many at once, on how much data. environment: the
# machine, the database and the data the limit is checked on.
# measure sends at_once requests together, rounds times, taking the paths in turn: give several, because the same request
# again and again measures the cache. at_once times rounds is a run: 20 requests at least for percentile 95; more when
# answers are quick, no more when they take seconds. at_least_bytes: the size of the smallest right answer, because an
# empty database is always fast. Without `paths`, another tool writes the samples.
objectives:
  - name: route-of-the-day
    what: "a driver opens the route of the day"
    percentile: 95
    limit_ms: 800
    load: "40 drivers at once, when the shift starts"
    environment: "the test server, PostgreSQL, a copy of the data of June"
    paths: [/routes/7, /routes/12]
    at_once: 40
    rounds: 10
    at_least_bytes: 2000
# The keys above whose values nobody confirmed yet, or the objectives, as objectives.<name>.
proposed: [objectives.route-of-the-day]
# Findings that were there already: still printed, but they do not fail the check. One entry each: {rule: OPS-P2, name:
# the one in square brackets, decision: "0012", the accepted decision that waives it, if any}. OPS-P6 needs the decision.
known: []
---

# performance-engineering

How fast this project has to be, and how that is measured. Written by the `performance-engineering` skill; the keys
above are read by a script.

## Notes

What the keys cannot say, such as who agreed the limits and when.
