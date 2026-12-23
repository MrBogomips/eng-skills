---
feature: <id>                     # the folder name under features_dir and matrices_dir
path: <path>                      # composition | component | new-flow
approved_by:                      # filled by the approver, never by the agent
approved_on:
states:                           # one row per state the user can see; stories are relative to the feature folder
  - {id: <state>, story: <Page>.stories.tsx#<Export>}
  - {id: server-error, story: <Page>.stories.tsx#<Export>, errors: [<API_ERROR_CODE>]}
---

# <Feature name>

<What the user does here. The source of the states: the design, the API contract.>

## Flow

<Only for `new-flow`: the steps in order and, when a prototype was tried, what was chosen, why, by whom and on which day,
with `open` for what nobody said. Otherwise remove this section.>
