---
summary: Claude Code skills and agents for engineering work - technical writing, documentation impact checks, architecture decision records and CI/CD pipelines.
---

# eng-skills

A Claude Code plugin with skills and agents for engineering work: technical writing, documentation impact
checks, architecture decision records and CI/CD pipelines, with independent reviewer agents. Each skill
carries a method and reads the project's own settings, so the same plugin fits projects with different
conventions.

## Why

Models write documentation, design notes and pipelines readily, but not to a project's conventions:
published text leaks internal IDs, documentation goes stale after a code change, decision records lose
track of what is still in force, pipelines grow slower and costlier with no measure of where the time goes.
These skills add the method and the checks that a plain request does not bring, and the reviewer agents
check written documentation and ADR registers in a separate context, independent of whoever wrote them.

## Included components

- [`technical-writing`](skills/technical-writing/SKILL.md): documentation for the audience each text reaches, without leaking project IDs.
- [`docs-impact`](skills/docs-impact/SKILL.md): which documentation sections a branch's code changes affect.
- [`adr`](skills/adr/README.md): architecture decision records, their archive and a generated index.
- [`cicd-pipelines`](skills/cicd-pipelines/README.md): CI/CD pipelines designed or optimized for pull request feedback time and billed minutes, measured on the repository's own runs when it has history.

## Agents

- `documentation-writer`: takes a scoped documentation pass in its own context.
- `documentation-reviewer`: reviews written or changed documentation independently, read-only.
- `adr-reviewer`: reviews a whole ADR register independently, read-only, in a fixed report.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Install the whole plugin: `adr` hands register reviews to the `adr-reviewer` agent, and the
documentation agents rely on `technical-writing`. To try the plugin from a checkout instead, see
[Development](#development).

## Quick start

```text
write an ADR for the decision to use PostgreSQL as our event store
```

You get a proposed ADR in the project's register (`docs/adr/` unless the project keeps ADRs elsewhere),
its row in the register's index, and `.eng-skills/adr.md`, which records the register's conventions. If
the repository does not show them, the skill asks first.

## Requirements

Python 3 for the bundled scripts (standard library only).

## Configuration

`adr` keeps its settings in `.eng-skills/adr.md` at the project root, which it creates the first time it
writes an ADR, and `cicd-pipelines` in `.eng-skills/cicd-pipelines.md`, created on first use.
`technical-writing` and `docs-impact` read an optional `## Documentation` section in the target project's
`CLAUDE.md` or `AGENTS.md`:

```markdown
## Documentation
- Reference ID patterns: `FR-\d+`, `PROJ-\d+`
- Published as a whole: `docs/user/**`, `contracts/*.yaml`, `CHANGELOG.md`
- Document language: English
- Style guide: none
- Docs source: https://github.com/example/payments-docs.git@main
- Docs impact map: `src/refunds/**` => `docs/api/refunds.md`
- Docs pages: off
```

`Published as a whole` also sets the doc set that `docs-impact` checks, but `docs-impact` scans only documentation formats (Markdown/MDX, reStructuredText, AsciiDoc, HTML) and excludes changelogs by default, so entries such as `contracts/*.yaml` and `CHANGELOG.md` above are ignored by it. The other three keys belong to `docs-impact`:

- `Docs source`: where the documentation lives when it is not the repository itself, a local path or a git URL,
  optionally `@<ref>`.
- `Docs impact map`: a code glob and the pages that document it (`<code glob> => <doc glob>`); repeat the key for
  each pair.
- `Docs pages: off`: skip GitHub Pages detection, URLs and the navigation check.

## Development

```sh
claude --plugin-dir .                  # try the plugin from this checkout
claude plugin validate .
python3 -m unittest discover tests
```

## License

MIT
