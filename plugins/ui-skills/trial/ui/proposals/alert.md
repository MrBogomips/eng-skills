---
component: alert
closest: text-field
approved_by: interface-owner
approved_on: 2026-12-08
---

# Proposal: alert

Screens need to tell the outcome of an action and the state of a page: a request was sent, the service is not
available. The closest component, `text-field`, has a message line, but that line describes one field and is
not announced when it changes. An alert is announced, has a title that names its kind, and stands on its own.
