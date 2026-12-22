---
component: <id>                     # lowercase with dashes; the file name is <id>.md
source: <kit_dir>/<Component>       # the component's folder
variants:                           # one entry per visual variant; [] when there is none
  - {id: <variant>, story: <Component>.stories.tsx#<Export>}
states:                             # one entry per state a user can see
  - {id: <state>, story: <Component>.stories.tsx#<Export>}
keyboard:                           # one entry per keyboard or focus requirement; the story drives the keyboard
  - {id: <requirement>, story: <Component>.stories.tsx#<Export>}
---

# <Component name>

<One sentence: what it is for, and what it is not for.>

## Props

| Prop | Type | Default | Notes |
|------|------|---------|-------|

## Events

## Keyboard and focus
