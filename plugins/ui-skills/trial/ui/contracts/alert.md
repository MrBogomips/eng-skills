---
component: alert
source: src/kit/Alert
variants:
  - {id: success, story: Alert.stories.tsx#Success}
  - {id: info, story: Alert.stories.tsx#Info}
  - {id: error, story: Alert.stories.tsx#ErrorAlert}
states: []
keyboard: []
---

# Alert

Tells the outcome of an action or the state of a page. Not for the error of a single field: the text field shows
that.

## Props

| Prop | Type | Default | Notes |
|------|------|---------|-------|
| `variant` | `success` \| `info` \| `error` | `info` | `error` is announced at once (`role="alert"`); the others politely (`role="status"`) |
| `title` | string | — | Required. Visible; names the kind of message, so color is never the only cue |
| `children` | node | — | The message |

## Events

None.

## Keyboard and focus

- Not focusable and no keys of its own. An action placed inside it keeps its own keyboard behaviour.
