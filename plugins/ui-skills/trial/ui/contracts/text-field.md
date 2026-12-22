---
component: text-field
source: src/kit/TextField
variants: []
states:
  - {id: default, story: TextField.stories.tsx#Default}
  - {id: with-hint, story: TextField.stories.tsx#WithHint}
  - {id: invalid, story: TextField.stories.tsx#Invalid}
  - {id: required, story: TextField.stories.tsx#Required}
  - {id: disabled, story: TextField.stories.tsx#Disabled}
keyboard:
  - {id: tab-and-type, story: TextField.stories.tsx#KeyboardEntry}
---

# Text field

A single-line text input with its visible label and one message line.

## Props

| Prop | Type | Default | Notes |
|------|------|---------|-------|
| `label` | string | — | Required. Visible; it is the field's accessible name |
| `hint` | string | — | Shown under the field and linked as its description |
| `error` | string | — | Marks the field invalid and replaces the hint as its description |
| `required` | boolean | `false` | Shows a mark next to the label, hidden from assistive technology |
| `disabled` | boolean | `false` | |
| other input attributes | — | — | Passed to the input, except `id`, `aria-invalid` and `aria-describedby` |

## Events

- `onChange`, `onBlur` and the other input events, unchanged.

## Keyboard and focus

- Reached with Tab in document order; clicking the label focuses the input.
- No keys of its own: typing goes into the input.
- Focus is shown with the focus ring token.
