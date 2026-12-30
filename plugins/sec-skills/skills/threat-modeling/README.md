---
summary: Writes and keeps a product's threat model in one committed file that reviewers read - boundaries, threats, invariants, accepted risks - and CI flags it when code at a way in changes.
---

# threat-modeling

The skill keeps a product's threat model in one file: where outside data gets in, text an AI agent reads included, what
could go wrong, which invariant in the code stops it and which risks were accepted. A check fails when a new way in
appears, or when a file the model depends on changes and nobody read the model again.

It also reviews code against the model, and lists what comes in without judging it.

## Why

A capable model finds the threats of a service when asked. Each time, though, the file has another shape and another
checker, one that fails at any edit in the source. Its reviews do not notice that an accepted risk names nobody, and
when it is asked only what comes in, the model starts proposing fixes. The skill fixes the form and ships a check that
watches only the files the model depends on. A threat is stopped by code and a test, accepted by a person, or open and
said so.

The plugin's reviewer reads the model in every review, of permissions and personal data too.

## Use cases

### Write the first threat model

- **Context:** the service takes requests, webhooks or text an agent reads, and nobody wrote down what could go wrong.
- **Action:** ask for the threat model, and for CI to say when it is out of date.
- **Result:** one file with boundaries, threats and invariants, and one CI step per check, whose reports name the open
  threats first.

### Know whether the model still holds

- **Context:** the code has changed since somebody last read the model.
- **Action:** ask whether the threat model is still right.
- **Result:** an independent report on the ways in it lacks and the invariants the code breaks, then an offer to correct it.

## How

Every threat in the file has one of three statuses, and moves between them only for the reasons below.

```mermaid
stateDiagram-v2
  accTitle: The life of a threat
  accDescr: A threat is written as open. It becomes controlled when code enforces its invariant and a test would fail without it. It becomes accepted when a person has accepted the decision it names. It opens again when the code or the decision no longer holds.
  direction LR
  [*] --> open
  open --> controlled: code and a test stop it
  open --> accepted: a person accepted the decision
  controlled --> open: the code or the test is gone
  accepted --> open: the decision no longer holds
%% ink1: open
%% ink2: controlled
%% ink3: accepted
```

- **Accepting is for people.** The skill proposes the decision and leaves the threat open. The check reads who accepted
  it, not who wrote the file: require owners for the model, the settings, the scripts and the decisions.
- **An open threat does not fail a check, and a review reports it as high.** Every check report names it first: failing
  on it would teach people to leave threats out. What fails is a threat said to be stopped or accepted with nothing
  behind it, and a class of findings left out without a reason.
- **Any edit to a watched file asks for a reading**, a comment included: read the change, then record the file.
- **The file lists open weaknesses.** Decide who may read it before committing it to a repository outsiders can see.
- **Reviews need the plugin's agent**, `security-design-reviewer`: install the whole plugin.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
write the threat model of this service, and have CI tell us when it is out of date
is our threat model still right?
what does this service take in from outside, and what does it do with it?
```

The first request writes the model, the settings file and a copy of the scripts in the project; the other two write
nothing there. A threat model you already have is moved into this form once you agree. After that, run a check from the
project root:

```sh
python3 .sec-skills/scripts/threat_modeling.py check model-current
```

After reading the model against a file that changed, record it:

```sh
python3 .sec-skills/scripts/threat_modeling.py seen --file src/Hooks/BookingHook.cs
```

## Configuration

`.sec-skills/threat-modeling.md`, proposed when the skill writes the model. A survey or a review does not create it; a
review offers it at the end. The file is committed with the project. A line in the project's `AGENTS.md` can move it:
then pass `--tailoring <file>` to every command, in CI too. A repository with several services has one file per service,
used the same way from the repository's root.

| Key | In the template | Meaning |
|---|---|---|
| `model` | `docs/security/threat-model.md` | where the threat model is |
| `source` | `src` | folders searched for ways in |
| `marks` | empty, with lists to copy | text that shows a way in, such as `.MapPost(` or `@RestController` |
| `watch` | empty | files or patterns to add: agent tools and prompts, startup code, workflows; needed when an agent reads outside data, or `marks` is empty |
| `decisions_dir` | `docs/adr` | where the project's decisions are |
| `exceptions` | empty | accepted decisions that waive a rule for one file, class or agent action; never for a threat, which is accepted in the model |

## Inputs and outputs

- **Settings file**: `.sec-skills/threat-modeling.md` (see [Configuration](#configuration)).
- **Threat model**: `docs/security/threat-model.md` in the template, written by the skill and committed. Its front matter
  holds the entries the checks read; the text below it is for people. The skill proposes a line for the
  project's `AGENTS.md` that sends reviewers to it.
- **Fingerprints**: a `.seen` file beside the settings file, `.sec-skills/threat-modeling.seen` by default: the files the
  model was read against, written by `seen` and committed.
- **Decisions**: read in `docs/adr` unless the settings say otherwise. The skill can propose one there; a person accepts
  it.
- **Checks**, run from the project's own copy of the scripts, `.sec-skills/scripts/`: `model-current` and
  `threats-handled`. Each exits with 0 (no findings), 1 (failed) or 2 (not run).
- **Review report**: findings with severity, rule, `path:line` and correction, accepted risks, decisions needed,
  coverage, and a YAML block a script can read.
- **Survey report**: what comes in, where it goes and what an agent can do, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later. In a git checkout, git too.
- Any language: the settings start from lists of marks for ASP.NET Core and Spring; for another stack the skill proposes
  one.

## Limitations

- A way in whose code holds none of the marks is not seen by the check; a review looks for it.
- The check knows that a file was recorded as read, not that somebody read it.
- `threats-handled` verifies that the code, the test and the decision are named and exist, and that the
  decision names the threat and who accepted it. Whether they do what they
  promise is for the review.
- It does not hunt for vulnerabilities, scan packages or attack the running system.

## Related skills

- **Pairs with**: [`access-control`](../access-control/README.md): who may call each operation; its review reads this model.
- **Pairs with**: [`data-protection`](../data-protection/README.md): the personal data at stake; its review reads this model.
- **Pairs with**: [`supply-chain`](../supply-chain/README.md): the packages and repositories the build takes code from.
- **Reviewer**: [`security-design-reviewer`](../../agents/security-design-reviewer.md): does the review, without the author's
  assessment, and reads this model in every review it does.
