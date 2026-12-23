# Simplicity rule catalog

Each rule has a stable identifier and a fixed severity. They hold for a design, a specification, a plan or a file
layout, not for code. An accepted decision whose `realizes` lists a rule adopts, specializes or waives it. Only a case
its text allows goes under *Waived by the project*. A proposed decision waives nothing.

Severity: **high** the system does not do something it must; **medium** a part to build and maintain that nobody needs;
**low** costs time or clarity.

No finding takes away a part that `given` lists in the tailoring, whatever the rule.

*Variants* names the tailoring key of `.eng-skills/design-simplifier.md` (`—`: none). *Verified by*: the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| SIM-F1 | high | Every requirement is met by a part of the design. | Written requirements and accepted decisions. Not to wishes nobody wrote down. | `requirements` | review: a requirement for which no part can be named, or that the design only repeats. When its number is missed because of something that can go, the finding falls under the rule for that; when no cut would meet the number, it is SIM-F1. |
| SIM-P1 | medium | Every part answers a requirement, a decision or a constraint that can be named today. | Components, layers, extension points, options, processes. Not to a function or a protection, such as a language, a backup or an audit trail: that is a question. A second copy or a faster way to the same content is neither. | `given` | review: a part whose reason is "later", "so that it can", or missing; an interface with one implementation and no second one required. |
| SIM-P2 | medium | A part is no bigger than the load it carries. | Caches, queues, replicas, precomputed data, separate services. | `size`, `maintainers` | review: the volume in the requirements or in `size` against what the part is for; when no volume is known, a question, not a finding. |
| SIM-P3 | medium | A fact is kept in one place. What is derived is generated from it, and nothing compares two copies. | Data, configuration, documents. Not to a copy a requirement asks for, such as an archive or an offline store. | — | review: the same fact in two files or tables, a job that keeps two copies in step, a value set twice. |
| SIM-S1 | medium | Setup has only steps that a requirement needs, and the ones a machine can do are one command. | Installation, configuration, first run. | `maintainers` | review: each step against the part it serves; values with a good default that are asked for all the same. |
| SIM-A1 | medium | A person or an agent opens, for one step of the work, only what that step needs. | Files that agents or people read or change as part of the work. Not to files only a program reads. | `file_budget_kb` | review: for each step, the files opened and their size: within `file_budget_kb` in all, no finding; without the key, only when most of what is opened does not serve the step; a file split by the kind of data when the work goes by something else. |
| SIM-A2 | low | A name says what the file holds, without an index. | Files and folders. | — | review: numbers or codes in the place of names; an index whose only job is to explain names. |
| SIM-A3 | low | Few files, each with a reader. | Records, indexes, checksums, reports. | — | review: a file nobody opens, a file for each small choice where one list would do, what git already keeps. |
