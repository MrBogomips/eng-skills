---
# What stops when a budget is spent. One sentence, agreed by the team.
budget_policy: "Until the budget is positive again, only reliability and security changes ship."
# Alerts on every objective below; an objective may carry its own `alerts` instead.
alerts:
  - {id: fast-burn, burn: 14.4, long_hours: 1, short_minutes: 5, severity: page}
  - {id: medium-burn, burn: 6, long_hours: 6, short_minutes: 30, severity: page}
  - {id: slow-burn, burn: 1, long_hours: 72, short_minutes: 360, severity: ticket}
objectives:
  - id: exit-availability
    service: gate
    good: "answered without a 5xx, the card provider's failures counted as bad"
    valid: "POST /exits"
    # The metric, log or probe the events are counted from.
    source: "http.server.request.duration"
    # Percent of valid events that are good.
    target: 99.9
    window_days: 30
    # measured (with measured_on: date) | agreed | provisional
    basis: provisional
    # live (with emitted_at: path:line and emitted_commit) | pending
    state: pending
---

# Service objectives

{One paragraph per objective: why it matters to the user, and why this target.}

## What the objectives do not see

- {A failure the indicators count as good, or never count.}

## To make the pending indicators live

- {What has to be emitted, and where.}
