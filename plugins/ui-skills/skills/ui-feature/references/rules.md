# ui-feature rules

Each rule has a stable ID and a fixed severity: **high** lets a defect reach users unnoticed, **medium** lets a later change break the interface, **low** costs clarity or maintenance. A reviewer does not change a severity. An accepted decision whose `realizes` names a rule is an exception to it, reported as such and not as a finding. Paths in "Applies to" are the tailoring settings of the same name.

| ID | Severity | Rule | Applies to | Does not apply to | Variants | Verified by |
|----|----------|------|------------|-------------------|----------|-------------|
| UI-C1 | high | The path of a change follows from what its diff touches: a `composition` touches neither the kit nor its contracts; a change that touches the prototype folder is a `new-flow`. | changes that touch a feature | changes that touch no feature | paths: `composition`, `component`, `new-flow` | check `diff` |
| UI-C2 | high | Every feature has a state matrix, approved by a person together with its path. | every folder of `features_dir`, or component file when it is a flat folder, from step 2 | the prototype; screens the baseline froze, until a change touches them | `feature_approver` | checks `coverage` and `diff`; reviewer compares the matrix with the design |
| UI-C3 | high | Every row of the matrix has a page story with simulated data that runs at least one assertion on what the state shows. | matrices in `matrices_dir` | — | — | checks `coverage` and `stories` |
| UI-C4 | medium | Views do not import the data layer: only containers do, and pass data to views as props. | files under `features_dir` | containers, stories, tests | `container_suffix` | check `ui-lint` |
| UI-C5 | medium | The prototype stands apart: nothing outside its folder imports from it, and it uses no file of the application. | every file under `source_dir`; pages, styles and scripts under `prototype_dir` | — | — | check `ui-lint` |
| UI-C6 | medium | The types of the API are generated from its contract and equal to what it generates: a changed contract shows as type errors. | `api_types` | a frontend that calls no API, or whose backend publishes no contract | `api_types_command` | check `api-types` |
