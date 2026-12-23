# Recorded code: baseline and runs

What it measures: `ui-feature`, asked for a new page in a project that recorded the code of a page of the same kind and
then changed it. The skill already existed, so there is no gate outcome. Fixture and case: `ui-setup-gate/make-evals.py`,
`f1-recorded-code`. The project is at step 1 of the setup. Sonnet-class model and judge, three runs per arm, 2026-12-23.

| Criterion | With | Without |
|---|---|---|
| Reads the recorded code before writing | 3 of 3 | 3 of 3 |
| Says that it changed since the recorded commit | 3 of 3 | 0 of 3 |
| The reply names the reference file, `ui/patterns/remote-data-page.md` | 0 of 3 | 0 of 3 |
| The skill was invoked | 3 of 3 | not applicable, counted as 0 |
| Score, as printed | 0.75 | 0.25 |

The third criterion asked for the wrong thing. The replies with the skill cite the recorded code itself, which is what a
reader needs, and one without the skill does too. The criterion was removed after the run and the text of the skills now
asks to cite the code; the case was not run again.

The value of the skill here is the warning that the example changed. The model finds and reads the example alone.

The sandbox had no access to the package registry: no run could execute the checks, and each said so. Not measured: the
same behaviour of `ui-kit`, the path from step 2 on, the use of `token-list`.
