---
summary: Writes, revises and reviews technical text for the audience each text reaches - doc comments, API references, manuals, release notes, messages - without leaking project IDs.
---

# technical-writing

Writes, revises, translates and reviews technical text for the reader it ends up with: doc comments, API
references, error messages, manuals, release notes, runbooks, code comments and work messages. You get
text that follows the recipe of its content type, keeps requirement and ticket IDs out of what users read,
and keeps them where contributors need them.

## Why

Published text leaks what only contributors understand: a requirement ID in a docstring, an internal host in
an OpenAPI file, a rewrite that drops a flag to be shorter. The leak goes unnoticed until the docs are
generated, and a plain request does not look for it. This skill decides each text's audience by where it ends up, writes user text from the contract,
checks every touched file with a bundled leak scanner and every rewrite with a fidelity check, and proposes a
diagram when a flow or lifecycle needs one.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
document the public API of the refunds module
write the release notes for v2.3 from the merged PRs
rewrite this README section for new users, shorter
```

For documents, the reply ends with four lines: the diagram drawn or proposed, the facts left out because no
source gives them, the leak scan and the fidelity check, each with its result. For an email or a chat
message, only the facts left out.

## Inputs and outputs

**Tailoring file**: `.eng-skills/technical-writing.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives.
The skill creates it the first time it works on a project's documents or code, from what the repository shows; not for
an email, and never in a review:

```yaml
id_patterns: ['FR-\d+', 'PROJ-\d+']
published: ['docs/user/**', 'contracts/*.yaml', CHANGELOG.md]
language: English
code_language: English
register_it: tu in docs and UI; Lei in formal email    # only for documents in Italian
content_types:
  - {glob: 'docs/concepts/**', type: concept}
glossary: none
style_guide: none
```

Up to 0.14 these settings were a `## Documentation` section of the instruction file. The skill copies its values into the
file the first time it writes and leaves the section as it is. `docs-impact` still reads its own lines there until it has
a file too: remove the section once both `.eng-skills/technical-writing.md` and `.eng-skills/docs-impact.md`
exist, or at once when it has no `Published as a whole`, `Docs source`, `Docs impact map` or `Docs pages` line.

Without it, the scanner's built-in rules still catch the common ID, tracker-key and host shapes.

## Requirements

Python 3 for the bundled scanner and fidelity check (standard library only); git for a scan of a branch's
changes.

## Limitations

- The scan is hygiene, not a security boundary: git history and source maps still carry what the source
  carries.
- It never invents a missing fact: it asks, or lists the gap in its reply.
