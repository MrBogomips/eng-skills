# Modernization rule catalog

Each rule has a stable identifier and a fixed severity. A change and a plan follow them; a review cites them. An
accepted decision whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under
*Waived by the project*. A proposed decision waives nothing.

Severity: **high** what the system does can change with nobody told; **medium** the work does not end, or its state
cannot be known; **low** costs time or clarity. No rule here is low.

A *result* is whatever a caller, a user, the database or another system can see: values, errors, rows, messages and their
order, what is saved together, who is allowed.

*Variants* names the tailoring key of `.eng-skills/legacy-modernization.md` (`—`: none). *Verified by*: the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| LEG-S1 | high | A change of structure changes no result. A new behavior is a step of its own, which says what is different. | Commits or pull requests that move, split, rename or replace code. Not to a defect corrected without moving code. | `steps` | review: compare with its new place each removed branch, limit, order of operations, rounding, default, error, side effect and its order, annotation or attribute, transaction and injected object; a result that differs, whether the commit says so or not, when the same commit also moves the code. |
| LEG-S2 | high | The touched part has tests of what it did before, which passed on the old code and stay in the repository. | The part that a change of structure touches. Not to a rename or a moved file with no other edit, when nothing reads the name at run time: serialization, column mapping, injection or configuration by name, reflection. A commit before the tests that only opens a place for them (a visible method, a parameter with today's value, lines taken unchanged into a method of the same class) counts as old code. | `pinned_with` | review: no such test; one that can only run on the new code, with no other at a place that did not move; an expected value changed together with the structure. Tests in a commit before the move hold the rule for the branches and limits they reach; the moved ones that no test reaches are a finding, one for all. That they passed there, or that they say `not run on the old code`, is a question under *Decisions needed*, not a finding. |
| LEG-S3 | medium | A result of the old code that looks wrong is kept, has a test that names it, and is asked about. | Results that contradict the project's documents, a comment or another place in the code. | — | review: such a result kept with no test and no word, in the branch or in the description. One corrected in silence is LEG-S1. |
| LEG-P1 | medium | Old and new code in use together have an end on record: a condition, an owner and a date. | Two versions of the same thing whose users are all released together with the change: a copy, a flag, a delegating class. Any other user makes it MIG-P3. | `coexisting` | review: two versions in use with no such end; a date that is past. |
| LEG-P2 | medium | Each step of a plan has an end that somebody can check, and so has the whole. | Plans of modernization in the repository. | `plan` | review: a step or a plan without it; a step said to be done whose end the repository contradicts. |
| LEG-P3 | medium | A plan pins a part before it changes what the part does, and starts where a mistake costs most and changes are frequent. | As LEG-P2. A step that says why it cannot wait and pins what it touches holds the rule. | `plan` | review: a change of behavior ahead of the tests of that part; an order with no reason from the code or its history. |

One result that differs is one finding under LEG-S1, with the values before and after for one input. No test at all is
one finding under LEG-S2 for the whole branch.

A review of this kind cites only the rules of this catalog. Layers, aggregates, missing locks, lost messages and slow
queries that were there before the branch are one sentence under *Outside this review*, and no finding: whoever moves
code answers for not changing it.
