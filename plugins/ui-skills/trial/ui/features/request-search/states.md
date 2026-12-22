---
feature: request-search
path: composition
approved_by: frontend-owner
approved_on: 2026-12-08
states:
  - {id: idle, story: RequestSearchPage.stories.tsx#Idle}
  - {id: loading, story: RequestSearchPage.stories.tsx#Loading}
  - {id: empty, story: RequestSearchPage.stories.tsx#Empty}
  - {id: loaded, story: RequestSearchPage.stories.tsx#Loaded}
  - {id: server-error, story: RequestSearchPage.stories.tsx#ServiceUnavailable, errors: [REQUESTS_UNAVAILABLE]}
---

# Request search

A person finds the support requests they sent by a word of the subject or by email address. The rows follow the
page with remote data card, with `idle` added for the page before the first search; the error row is the error
code the requests API declares for this call.

The path is `composition`: the text field, the button and the alert of the kit cover every state.
