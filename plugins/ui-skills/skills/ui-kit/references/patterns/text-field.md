---
pattern: text-field
rules: [UI-K2, UI-K3, UI-K4]
---

# Text field

A single-line input with a visible label and one message line.

- **States with a story:** `default`, `with-hint`, `invalid`, `required`, `disabled`.
- **Label:** always visible and the accessible name; never a placeholder alone.
- **Message:** the hint, or the error when there is one, linked with `aria-describedby`; the error also sets
  `aria-invalid`. The invalid story asserts the accessible description.
- **Required:** the mark next to the label is hidden from assistive technology; the input carries `required`.
- **Keyboard entries:** reached with Tab; clicking the label focuses the input.
