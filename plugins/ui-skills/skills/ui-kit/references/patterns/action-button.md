---
pattern: action-button
rules: [UI-K2, UI-K3, UI-K4]
---

# Action button

Starts an action on the current page. Navigation is a link, not this pattern.

- **States with a story:** each visual variant, `busy` and `disabled`.
- **Busy:** `aria-busy="true"`, not activatable, the label says what is running.
- **Keyboard entries:** activation with Enter and with Space; a disabled button is skipped by Tab.
- **Variant names:** `primary`, `secondary`, `danger`. One `primary` per view.
- `type` defaults to `button`; `submit` is chosen explicitly inside a form.
