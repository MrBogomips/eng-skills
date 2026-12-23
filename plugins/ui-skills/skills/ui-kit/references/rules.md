# ui-kit rules

Each rule has a stable ID and a fixed severity: **high** lets a defect reach users unnoticed, **medium** lets a later change break the interface, **low** costs clarity or maintenance. A reviewer does not change a severity. An accepted decision whose `realizes` names a rule is an exception to it, reported as such and not as a finding. Paths in "Applies to" are the tailoring settings of the same name.

| ID | Severity | Rule | Applies to | Does not apply to | Variants | Verified by |
|----|----------|------|------------|-------------------|----------|-------------|
| UI-K1 | medium | A new kit component starts from a search of the kit and a proposal that names the closest existing component; the interface owner approves it. | every component in `kit_dir` | a compatible fix to an existing component; components the baseline froze | `kit_approver` | check `coverage` for the approved proposal, from step 1; reviewer for the quality of the search |
| UI-K2 | high | Every kit component has a written contract, before its markup: props, variants, states, events, keyboard and focus. | every folder of `kit_dir`, or component file when it is a flat folder, from step 2 | stories and tests; components the baseline froze | — | check `coverage` |
| UI-K3 | high | Every variant and state of a contract has a story that runs at least one assertion on what it shows. | contracts in `contracts_dir` | — | — | checks `coverage` and `stories`; reviewer samples new assertions |
| UI-K4 | high | The keyboard and focus requirements of a contract are verified by an interaction test that drives the keyboard. | contracts with `keyboard` entries | — | — | check `coverage` |
| UI-K5 | medium | Kit code imports neither views nor data: only the kit, the compiled tokens and packages. | component files under `kit_dir` | kit stories and tests | `kit_type`: `own-kit` | check `ui-lint` |
| UI-K6 | medium | Styles outside the kit do not override kit styles. | style files outside `kit_dir` | the prototype | `kit_class_prefix`, one or a list | check `ui-lint` |
| UI-K7 | medium | Only the kit imports the packages it is built on: the adopted library, or the unstyled primitives under a kit of the project's own. | code outside `kit_dir` | the prototype | `kit_type`: `own-kit`, `adopted-library`; `kit_packages` | check `ui-lint` |
| UI-K8 | medium | Outside the kit, a control the kit has a component for is never written as a native element. | code outside `kit_dir` | the prototype, stories and tests | `kit_elements` | check `ui-lint` |
