---
pattern: form-submission
rules: [UI-C2, UI-C3, UI-C4]
---

# Form submission

A form that sends data to the backend.

- **Matrix rows:** `idle`, `invalid` (client validation), `submitting`, `submitted`, `server-error`; one more
  row for each error code the API declares for the call.
- **Invalid:** errors are shown on the fields through the kit's text field, and focus moves to the first invalid
  field on submit.
- **Submitting:** the submit button is busy; the fields keep their values.
- **Outcome:** success and server errors are announced with the kit's status message.
