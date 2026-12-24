# ADR quality criteria

Shared by the `adr` skill, which checks a draft against them, and by the `adr-reviewer` agent, which cites
them by ID in its findings. The severity is fixed per criterion so that two reviews of the same register
rank the same finding the same way.

Severity: **high** the register says something false about what is in force; **medium** readers follow the wrong decision
or miss its cost; **low** costs clarity.

*Variants* names the tailoring keys (front matter of the tailoring file) that change how the criterion is read (`—`:
none). *Verified by* names the check, or `review` with what the reviewer looks for.

## Single ADR

| ID | Severity | Criterion | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| ADR-Q1 | medium | One decision per ADR. Rules that only detail how the decision is applied belong to it; a choice that could be reversed on its own is a second decision. | Every ADR in the active register. Not to details of the same decision. | — | review: a choice in the text that could be reversed on its own |
| ADR-Q2 | low | The rule sentence says what is imposed, in one prescriptive sentence of at most 25 words ("Patient records are encrypted at rest with one key per clinic"), not what the ADR is about ("About encryption"). | ADRs in force and proposed ones: the rule field, or the rule cell of the index when `rule_field` is `none`. | `rule_field` | review: a topic in the place of a rule, or more than 25 words |
| ADR-Q3 | low | The context holds facts and constraints, with their source; it does not argue for the solution. | Every ADR. | `headings` | review: a sentence of the context that praises the chosen option, or a figure with no source |
| ADR-Q4 | low | The drivers are listed, measurable where possible. | ADRs whose template has a place for them; otherwise a template gap. | `template`, `headings` | review: no list of drivers |
| ADR-Q5 | low | The options considered are real alternatives, the chosen one included, each with the reason it was kept or rejected. | As ADR-Q4. | `template`, `headings` | review: one option only, or an option with no reason |
| ADR-Q6 | low | The decision is a short list of verifiable rules. | Every ADR. | `headings` | review: a rule nobody could say is broken or kept |
| ADR-Q7 | medium | The consequences include the negative ones the decision accepts. An ADR with only benefits hides its cost. | Every ADR; without a place in the template, a template gap. | `consequence_labels` | review: the consequences name no cost |
| ADR-Q8 | high | The verification names a check that exists (architecture test, CI gate, review rule) or says the decision is left to review. A check that does not exist is never claimed. | Every ADR that names a check. Without a place in the template, a template gap. | `template`, `headings` | review: look for the named check in the repository |
| ADR-Q9 | high | The status is set by people: a new ADR is proposed until the user says it was accepted, by whom and when. An accepted ADR's body does not change: a changed decision is a new ADR. | Every ADR. Not a corrected typo or a link rewritten after a move. | `statuses` | review: with the history at hand, a body changed after the acceptance; an acceptance with nobody behind it is a question |

## Register

| ID | Severity | Criterion | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| ADR-R1 | high | Accepted ADRs do not contradict each other. An exception to an accepted ADR is an ADR that cites it. | ADRs in force. A proposed ADR that contradicts one in force is not a finding: it says so in its text. | — | review: two rules that cannot both be kept in the same place |
| ADR-R2 | medium | Lineage is declared on the newer ADR; the superseded ADR changes only in its status (frontmatter and status line). | ADRs that supersede another. Rewriting a link after a move is not a change. | `status_field` | review: no `supersedes` and no sentence in the newer ADR |
| ADR-R3 | high | A superseded ADR is superseded by an accepted one. | ADRs whose status names a successor. | `statuses`, `superseded_pattern` | review: the status of the successor |
| ADR-R4 | medium | Superseded ADRs live in the archive folder, not in the active register. | ADRs whose status matches `superseded_pattern`. | `archive_dir`, `superseded_pattern` | check `adr_index.py check` |
| ADR-R5 | medium | The index matches the files and every active ADR has a rule sentence that is not older than the ADR. | Registers with an index. Without one, it is reported as missing. | `index_file`, `area_indexes`, `labels` | check `adr_index.py check` |
| ADR-R6 | medium | Links between ADRs resolve, including links to archived ADRs. | Relative links in the register and in the archive. | `adr_dir`, `archive_dir` | check `adr_index.py check` |
| ADR-R7 | low | A decision the repository shows in force (code, configuration, project documents) has an ADR. | Decisions within the scope of the register, as the tailoring says. | the *Register scope* section | review: the code or the configuration that shows it |

## Project template gaps

When the project has its own template, the ADR follows it as it is. The criteria the template has no
place for (typically ADR-Q4, ADR-Q5, ADR-Q7, ADR-Q8, the rule sentence) are reported as template gaps,
with what each one loses. Changing the template is the user's decision.
