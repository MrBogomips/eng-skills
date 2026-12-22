# ADR quality criteria

Shared by the `adr` skill, which checks a draft against them, and by the `adr-reviewer` agent, which cites
them by ID in its findings. The severity is fixed per criterion so that two reviews of the same register
rank the same finding the same way.

## Single ADR

| ID | Criterion | Severity |
|---|---|---|
| ADR-Q1 | One decision per ADR. Rules that only detail how the decision is applied belong to it; a choice that could be reversed on its own is a second decision. | medium |
| ADR-Q2 | The rule sentence says what is imposed, in one prescriptive sentence of at most 25 words ("Patient records are encrypted at rest with one key per clinic"), not what the ADR is about ("About encryption"). | low |
| ADR-Q3 | The context holds facts and constraints, with their source; it does not argue for the solution. | low |
| ADR-Q4 | The drivers are listed, measurable where possible. | low |
| ADR-Q5 | The options considered are real alternatives, the chosen one included, each with the reason it was kept or rejected. | low |
| ADR-Q6 | The decision is a short list of verifiable rules. | low |
| ADR-Q7 | The consequences include the negative ones the decision accepts. An ADR with only benefits hides its cost. | medium |
| ADR-Q8 | The verification names a check that exists (architecture test, CI gate, review rule) or says the decision is left to review. A check that does not exist is never claimed. | high |
| ADR-Q9 | The status is set by people: a new ADR is proposed until the user says it was accepted, by whom and when. An accepted ADR's body does not change: a changed decision is a new ADR. | high |

## Register

| ID | Criterion | Severity |
|---|---|---|
| ADR-R1 | Accepted ADRs do not contradict each other. An exception to an accepted ADR is an ADR that cites it. | high |
| ADR-R2 | Lineage is declared on the newer ADR; the superseded ADR changes only in its status (frontmatter and status line). Rewriting a link after a move is not a change. | medium |
| ADR-R3 | A superseded ADR is superseded by an accepted one. | high |
| ADR-R4 | Superseded ADRs live in the archive folder, not in the active register. | medium |
| ADR-R5 | The index matches the files and every active ADR has a rule sentence that is not older than the ADR (`adr_index.py check`). | medium |
| ADR-R6 | Links between ADRs resolve, including links to archived ADRs. | medium |
| ADR-R7 | A decision the repository shows in force (code, configuration, project documents) has an ADR. | low |

## Project template gaps

When the project has its own template, the ADR follows it as it is. The criteria the template has no
place for (typically ADR-Q4, ADR-Q5, ADR-Q7, ADR-Q8, the rule sentence) are reported as template gaps,
with what each one loses. Changing the template is the user's decision.
