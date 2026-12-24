# Modernization rule catalog

Each rule has a stable identifier and a fixed severity. A change and a plan follow them; a review cites them. An
accepted decision whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under
*Waived by the project*. A proposed decision waives nothing.

Severity: **high** what the system does can change with nobody told; **medium** the work does not end, or its state
cannot be known; **low** costs time or clarity. No rule here is low.

*Variants* names the tailoring key of `.eng-skills/legacy-modernization.md` (`—`: none). *Verified by*: the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| LEG-S1 | high | A change of structure changes no result. A new behavior is a step of its own, which says what is different. | Commits or pull requests that move, split, rename or replace code. Not to a defect corrected without moving code. | `steps` | review: compare each removed branch, limit, order of operations, rounding and default with its new place; a result that differs, whether the commit says so or not, when the same commit also moves the code. |
| LEG-S2 | high | The touched part has tests of what it did before, which passed on the old code and stay in the repository. | The part that a change of structure touches. Not to code that a tool moves without editing it, such as a rename by the compiler. | `pinned_with` | review: no such test; one that can only run on the new code, with no other at a place that did not move; an expected value changed together with the structure. That they passed before is read from the order of the commits, or is a question. |
| LEG-S3 | medium | A result of the old code that looks wrong is kept, has a test that names it, and is asked about. | Results that contradict the project's documents, a comment or another place in the code. | — | review: such a result kept with no test and no word, in the branch or in the description. One corrected in silence is LEG-S1. |
| LEG-P1 | medium | Old and new code in use together have an end on record: a condition, an owner and a date. | Two versions of the same thing inside the project: a copy, a flag, a delegating class. What others outside the change use is MIG-P3. | `coexisting` | review: two versions in use with no such end; a date that is past. |
| LEG-P2 | medium | Each step of a plan has an end that somebody can check, and so has the whole. | Plans of modernization in the repository. | `plan` | review: a step or a plan without it; a step said to be done whose end the repository contradicts. |
| LEG-P3 | medium | A plan pins a part before it changes what the part does, and starts where a mistake costs most and changes are frequent. | As LEG-P2. A step that says why it cannot wait and pins what it touches holds the rule. | `plan` | review: a change of behavior ahead of the tests of that part; an order with no reason from the code or its history. |

One result that differs is one finding under LEG-S1, with the values before and after for one input. No test at all is
one finding under LEG-S2 for the whole branch.

A review of this kind cites only the rules of this catalog. Layers, aggregates, missing locks, lost messages and slow
queries that were there before the branch are one sentence under *Outside this review*, and no finding: whoever moves
code answers for not changing it.
