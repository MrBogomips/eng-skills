---
component: button
source: src/kit/Button
variants:
  - {id: primary, story: Button.stories.tsx#Primary}
  - {id: secondary, story: Button.stories.tsx#Secondary}
  - {id: danger, story: Button.stories.tsx#Danger}
  - {id: small, story: Button.stories.tsx#Small}
states:
  - {id: busy, story: Button.stories.tsx#DangerBusy}
  - {id: disabled, story: Button.stories.tsx#Disabled}
keyboard:
  - {id: activate-with-enter-and-space, story: Button.stories.tsx#KeyboardActivation}
  - {id: disabled-is-skipped, story: Button.stories.tsx#KeyboardSkipsDisabled}
---

# Button

Starts an action on the current page. Navigation uses a link, not a button.

## Props

| Prop | Type | Default | Notes |
|------|------|---------|-------|
| `variant` | `primary` \| `secondary` \| `danger` | `primary` | One primary action per view; `danger` for destructive actions |
| `size` | `small` \| `medium` | `medium` | `small` only inside dense rows |
| `loading` | boolean | `false` | Busy: `aria-busy`, cannot be activated again |
| `disabled` | boolean | `false` | |
| `type` | `button` \| `submit` \| `reset` | `button` | `submit` only inside a form |
| `children` | node | — | Visible text that names the action |

## Events

- `onClick`: activation by pointer, Enter or Space. Not fired while busy or disabled.

## Keyboard and focus

- Reached with Tab in document order; skipped when disabled or busy.
- Enter and Space activate it.
- Focus is shown with the focus ring token.
