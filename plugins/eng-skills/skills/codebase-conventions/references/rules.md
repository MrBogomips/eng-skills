# Convention rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under *Waived by the
project*. A proposed decision waives nothing.

The *record* is the tailoring file, `.eng-skills/codebase-conventions.md`; the *guide* is the document it names or,
without a record, the one where the project writes its conventions.

Severity: **high** something wrong reaches users with nobody told; **medium** code goes unchecked, or whoever comes next
is led to do the wrong thing; **low** costs time or clarity. No rule here is high.

*Variants* names the tailoring key (`—`: none). *Verified by*: the reviewer's reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| CON-G1 | medium | The guide says what the code does. What the code does not do yet is marked as new. | Projects with a guide. Without one, nothing: that is no finding. | `guide` | review: a convention that most of the code it speaks of does not follow, with no mark; a place to copy from that does not open. |
| CON-G2 | low | When two ways of doing the same thing live side by side, the guide says which one is for new code. | Projects with a guide, and two ways each in two places or more, in code of the same kind. A branch that departs from the usual way is CON-N1 or CON-N2, not this. | `guide` | review: both ways, with a place each, and no word on which. |
| CON-C1 | medium | A convention that the guide says a tool keeps is kept by it: the tool runs in CI, reads the committed configuration and fails the build. | Entries of `checks` with `state: built`; tools named in *Kept by* of the guide. Not a configuration file that only editors read and that nobody says is a check. | `checks` | review: a tool that no job and no build file runs; a rule that only warns where nothing turns warnings into errors; in .NET, IDE style rules with neither `EnforceCodeStyleInBuild` nor `dotnet format --verify-no-changes` in CI. |
| CON-N1 | medium | New code follows the guide. | Code the scope adds or changes, and a convention the guide states, marked new or not. A departure from one marked proposed is no finding: it goes under *Decisions needed*, with its place. Code that was there before the branch is no departure from a new one. | `guide` | review: the departure, with the row of the guide in the text. |
| CON-N2 | low | Where the guide is silent, or there is none, new code does what the code of the same kind does. | A way seen in two places or more, with no example of the other before the branch. Not what differs for a reason that the code shows. | — | review: the departure, with two places that do it the usual way in the text. |
| CON-L1 | medium | Every part is built and tested by CI. | Projects, modules and packages in the repository: a project out of the solution, a module out of the parent, a folder that no job names. Which tests it needs is TST-S6. | `parts` | review: the part, and the command of CI that does not reach it. |
| CON-K1 | medium | The record and the repository agree. | Projects with a record. | every key | review: a value not planned that the repository contradicts, or a planned one that is already there, when no other rule covers it. |

How to look for CON-N1 and CON-N2: for each file, type, method, mapping and message that the scope adds, open two that
were there before and are of the same kind, and compare them part by part: folder and name, modifiers, constructors, what
is passed in, how it is mapped and registered, how it fails, how it is tested by name. Only then say that it follows.

One departure repeated in several files is one finding, with the first place in *Where* and the others in the text.

A review of conventions cites only the rules of this catalog. Wrong behavior, a missing test, a dependency between
layers, a slow query, a message lost: these are not conventions, also when the documents promise otherwise. Each is one
sentence under *Outside this review*, and no finding.
