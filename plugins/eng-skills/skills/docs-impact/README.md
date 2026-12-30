---
summary: Before a branch is delivered, reports which public documentation sections its code changes leave wrong, incomplete or unreachable, and what each needs.
---

# docs-impact

Checks, before a branch is delivered, whether its code changes affect the public documentation: README, user
guide, API reference pages or a GitHub Pages site. You get a report of the sections the branch makes wrong,
incomplete or unreachable, what each one needs, the new public elements no page documents, and a verdict.

## Why

A branch changes the code while the documentation keeps describing it as it was, and nobody notices until a
reader follows a removed flag. This skill scans the whole doc set for what the diff touches, adds the impacts no shared term reveals, and
leaves the fix to a separate step, so the report stays a check, not a rewrite.

## Use cases

### Before the pull request

- **Context:** a branch renames a flag, and the user guide still shows the old one.
- **Action:** ask which documentation the branch affects, or let the skill run before the final pull request.
- **Result:** a report of the sections to change, each with what it needs, and a verdict. No page is edited.

### Before a release

- **Context:** many branches were merged since the last release.
- **Action:** ask what the range from the last tag makes stale.
- **Result:** the same report over the whole range, with the new public elements that no page documents.

## Usage

Claude Code picks the skill before the final pull request of a branch, or when you ask:

```text
which documentation does this branch affect?
what docs does the range v1.4..HEAD make stale?
```

It never edits documentation. At the end it offers the `documentation-writer` agent to make the changes, or
the `documentation-reviewer` agent to review the affected pages.

## Configuration

The settings file is `.eng-skills/docs-impact.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. None is
needed: by default the skill checks `README*`, `docs/**`, `doc/**` and top-level `*.md` in the repository. It creates the
file when you give it a setting, when the defaults do not fit the project, or when it finds the earlier form:

```yaml
docs: [README.md, 'docs/**']
source: https://github.com/example/payments-docs.git
source_ref: main
map:
  - {code: 'src/refunds/**', docs: docs/api/refunds.md}
pages: off
```

`docs` sets the documents to check; `source` points to documentation kept outside the repository, a local path or a
git URL; each entry of `map` ties code to the pages that document it; `pages: off` skips GitHub Pages detection and the
navigation check. [Every key in detail](references/configuration.md). The file is committed with the project.

Up to 0.14 these were lines of a `## Documentation` section of the instruction file: their values are copied into the
file, and the section can go once `.eng-skills/technical-writing.md` exists too.

## Inputs and outputs

- **Settings file**: `.eng-skills/docs-impact.md`, optional, see [Configuration](#configuration).
- **Report**: a Markdown file in the session's scratch folder, or the path you give, with the impacted
  sections and an assessment.

## Requirements

Python 3.9 or later (standard library only) and git 2.28 or later.

## Limitations

- It scans documentation formats only (Markdown/MDX, reStructuredText, AsciiDoc, HTML) and excludes
  changelogs; an OpenAPI file in the doc set is skipped.
- The navigation check needs an explicit navigation (an MkDocs `nav:` or a hand-written Docusaurus
  sidebar); no site is built and no link is followed.
- An empty result covers shared terms and mappings, not behaviour described only in prose: the skill reads
  the diff for those.
- With an external docs source it cannot see edits already made in the branch, and skips the navigation
  check.

## Related skills

- **Pairs with**: [`technical-writing`](../technical-writing/README.md): writes and revises the documentation.
- **Pairs with**: [`documentation-writer`](../../agents/documentation-writer.md): makes the changes, when you accept the
  offer.
- **Reviewer**: [`documentation-reviewer`](../../agents/documentation-reviewer.md): reviews the affected pages, when you
  accept the offer.
