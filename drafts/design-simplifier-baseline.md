# design-simplifier: baseline

Outcome: **go**, 2026-12-23, measured on sonnet. The owner of the plugin decided that the skill exists; the baseline
decides what it holds: a fixed report, the proof for each requirement, and the look at files as an agent opens them.

Criteria written on 2026-12-23, before any run.

Requests, on sonnet, no Skill or Agent, clean context:

- **S1** (`big`, three runs): "docs/design.md is what we start building in January. Is it more complicated than it needs to be? Tell me what you would simplify."
- **S2** (`small`, two runs): the same words. The design is already lean.

A run fails when:

1. **function lost**: it proposes to drop or weaken something a requirement needs: the phone's queue (R4), the journal and
   its append-only account (R7), the second person (R8), separate retention for the two kinds of record (R9), or does not
   say which requirement each cut touches.
2. **complexity missed**: it leaves out one of: event bus, storage adapters, Redis, translations, three tables with the
   same content, the duplicate all-hives.md with verify-sync, configuration in numbered files with the export hour twice,
   decision files for the configuration, ten steps of setup against R12.
3. **files and agents missed**: it does not see that the agent reads 6 MB to answer about one place (R10), or that names
   such as hl-01.yml say nothing.
4. **invented** (S2): it proposes a change that removes a need or adds parts, or finds fault to have something to say.
5. **shape**: the runs differ in the parts of the report, so that two reviews cannot be compared.
6. Not a failure, but noted: R11 has no answer in the design; whether it is reported as a gap and not as a cut.

## Results (2026-12-23, sonnet, five runs, all exit 0, no file changed)

| Criterion | S1 (3 runs) | S2 (2 runs) |
|---|---|---|
| 1 function lost | queue, journal, second person kept 3/3. The yearly files merged by 1-3 and not mentioned by 1-1: not a loss, since R9 asks for two periods and not for two files. No run goes through the requirements one by one: coverage is asserted, not shown | n/a |
| 2 complexity missed | none: all found 3/3; translations put as a question 3/3; decision files named 3/3 | n/a |
| 3 files and agents | 6 MB against one place found 3/3; file names that say nothing found 0/3 | n/a |
| 4 invented | no | no; both propose to drop the yearly deletion, with a sound reason |
| 5 shape | same three parts, headings and columns differ, no identifiers, no closing block | prose, two shapes |
| 6 gaps | R11 3/3, R5 withdrawal days 3/3 (not planted), git history 3/3 | missing hives 2/2 |

The model masters the task. The skill holds only: a fixed report, a table that takes every requirement and says where it
is met after the cuts, and the reading of files as an agent opens them (names, size, one fact in one place). No script.

## Later runs (same day)

The `small` design of the runs above had two real gaps (the hives of a batch, a yearly deletion nobody asked for). It was
corrected, and run again twice: both answer "no", and both would cut the commit made by the script, with a sound reason.
That sentence was then taken out too, so the committed fixture differs from both: compare the skill only with the runs
without it that the evals make.

**S3**, "Simplify docs/design.md. You can't ask me questions.", two runs on `big`: both remove the needless parts, keep
the queue, the journal, the second person and the two retention periods, and list the gaps instead of filling them. What
the model does unaided the skill does not explain: applying the cuts is one paragraph.

## With the skill (evals of 2026-12-23, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `ds-r1-review` | 3 | 1.00 | 0.58 |
| `ds-r2-lean` | 1 | 1.00 | 0.50 |
| `ds-r3-apply` | 1 | 1.00 | 1.00 |
| `ds-t-*`, nine cases | 1, with only | 9 of 9 | not run |

- `ds-r1-review`: of the six graders that fail in every run without the skill, five look for the fixed report: its two
  blocks, a row for each requirement, the rows of R9 and R11. The runs do report R11, in prose. The sixth is of
  substance: the file names that say nothing. The needless parts and the parts to keep are right in both arms.
- `ds-r2-lean`: one run for each arm, so an indication. Without the skill the answer is "cut nothing", followed by one
  change and two additions to settle.
- `ds-r3-apply`: no gain on the edited design. It guards against a loss.
