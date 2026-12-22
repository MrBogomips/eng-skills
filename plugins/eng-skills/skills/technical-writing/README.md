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

The skill reads an optional `## Documentation` section in the project's `CLAUDE.md` or `AGENTS.md`, and
offers it once when it is missing:

```markdown
## Documentation
- Reference ID patterns: `FR-\d+`, `PROJ-\d+`
- Published as a whole: `docs/user/**`, `contracts/*.yaml`, `CHANGELOG.md`
- Document language: English (code identifiers: English)
- Register (IT): tu in docs and UI; Lei in formal email
- Content types: `docs/concepts/**` → concept, `docs/guides/**` → how-to
- Glossary: none
- Style guide: none
```

`Register (IT)` applies only to Italian documents. `docs-impact` reads `Published as a whole` too.

Without it, the scanner's built-in rules still catch the common ID, tracker-key and host shapes.

## Requirements

Python 3 for the bundled scanner and fidelity check (standard library only); git for a scan of a branch's
changes.

## Limitations

- The scan is hygiene, not a security boundary: git history and source maps still carry what the source
  carries.
- It never invents a missing fact: it asks, or lists the gap in its reply.
