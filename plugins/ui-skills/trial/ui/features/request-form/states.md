---
feature: request-form
path: component
approved_by: frontend-owner
approved_on: 2026-12-08
states:
  - {id: idle, story: RequestFormPage.stories.tsx#Idle}
  - {id: invalid, story: RequestFormPage.stories.tsx#Invalid}
  - {id: submitting, story: RequestFormPage.stories.tsx#Submitting}
  - {id: submitted, story: RequestFormPage.stories.tsx#Submitted}
  - {id: server-error, story: RequestFormPage.stories.tsx#ServiceUnavailable, errors: [REQUESTS_UNAVAILABLE]}
  - {id: rejected, story: RequestFormPage.stories.tsx#Rejected, errors: [REQUEST_REJECTED]}
---

# Request form

A person sends a support request with an email address and a subject. The rows follow the form submission card;
the two error rows are the error codes the requests API declares for this call.

The path is `component`: the outcome of the submission needs the kit's status message, which the kit does not
have yet. The same change adds `Alert` to the kit.
