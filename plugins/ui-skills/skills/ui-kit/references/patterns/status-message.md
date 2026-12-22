---
pattern: status-message
rules: [UI-K2, UI-K3, UI-A1]
---

# Status message

Tells the outcome of an action or the state of a page: success, information, error.

- **Variants with a story:** `success`, `info`, `error`.
- **Announcement:** `error` uses `role="alert"`; `success` and `info` use `role="status"`. The stories assert the
  role and the text.
- **Not color alone:** each variant has a visible title or a text prefix that names it.
- **Keyboard entries:** none, unless the message holds an action; then that action's own entries apply.
