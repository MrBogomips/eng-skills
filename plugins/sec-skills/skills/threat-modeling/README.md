---
summary: Writes and keeps a product's threat model in one committed file that reviewers read - boundaries, threats, invariants, accepted risks - and CI flags it when code at a way in changes.
---

# threat-modeling

The threat model is one file: where outside data gets in, what could go wrong, which invariant in the code stops it,
which risks somebody accepted, and what reviewers should report. A check fails when a new way in appears, or when the
code at a known one changes and nobody read the model again.

## Why

A capable model finds the threats of a service when asked, text injected into an agent included. Each time, though, the
file has another shape, other states and another checker, usually one that fails at every edit until people stop
reading it. A risk marked as accepted names nobody, and asked only what comes in, it starts proposing fixes. The skill
fixes the form, ships a check that watches only the files that matter, and ties each threat to code and a test, or to a
decision a person accepted.

## How

- **A prompt is not a control.** A limit written in an agent's instructions leaves its threat open until code enforces
  it.
- **Accepting is for people.** The skill proposes the decision and leaves the threat open.
- **An open threat does not fail a check.** Every report names it first: a check that failed on it would teach people to
  leave threats out. What fails is a threat said to be stopped or accepted with nothing behind it.
- **The file lists open weaknesses.** Decide who may read it before committing it to a repository outsiders can see.
- **Reviews need the plugin's agent**, `security-design-reviewer`: install the whole plugin.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
write the threat model of this service, and have CI tell us when it is out of date
is our threat model still right?
what does this service take in from outside, and what does it do with it?
```

Run a check from the project root:

```sh
python3 .sec-skills/scripts/threat_modeling.py check model-current
```

After reading the model against a file that changed, record it:

```sh
python3 .sec-skills/scripts/threat_modeling.py seen --file src/Hooks/BookingHook.cs
```

## Inputs and outputs

- **Settings**: `.sec-skills/threat-modeling.md` (see Configuration).
- **Threat model**: `docs/security/threat-model.md` by default. Its front matter holds the entries the checks read; the
  text below it is for people. A line in the project's `AGENTS.md` sends reviewers to it.
- **Fingerprints**: `.sec-skills/threat-modeling.seen`, the files the model was read against, written by `seen`.
- **Checks**, run from the project's own copy of the scripts, `.sec-skills/scripts/`: `model-current` and
  `threats-handled`. Each exits with 0 (no findings), 1 (failed) or 2 (not run).
- **Review report**: findings with severity, rule, `path:line` and correction, accepted risks, decisions needed,
  coverage, and a YAML block a script can read.
- **Survey report**: what comes in, where it goes and what an agent can do, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later, and git.
- Any language: the settings start from lists of marks for ASP.NET Core and Spring; for another stack the skill proposes
  one.

## Configuration

`.sec-skills/threat-modeling.md`, created on first use; a line in the project's `AGENTS.md` can move it.

| Key | Default | Meaning |
|---|---|---|
| `model` | `docs/security/threat-model.md` | where the threat model is |
| `source` | `src` | folders searched for ways in |
| `marks` | by stack | text that shows a way in, such as `.MapPost(` or `@RestController` |
| `watch` | empty | files or patterns to add: agent tools and prompts, startup code, workflows |
| `decisions_dir` | `docs/adr` | where the project's decisions are |
| `exceptions` | empty | accepted decisions that waive a rule for one file, class or agent action |

## Limitations

- A way in whose code holds none of the marks is not seen by the check; a review looks for it.
- The check knows that a file was recorded as read, not that somebody read it.
- `threats-handled` verifies that the code, the test and the decision are named and exist, and that the
  decision names the threat and who accepted it. Whether they do what they
  promise is for the review.
- It does not hunt for vulnerabilities, scan packages or attack the running system.

## Related skills

- **Pairs with**: [`access-control`](../access-control/README.md): who may call each operation.
- **Pairs with**: [`data-protection`](../data-protection/README.md): the personal data at stake.
