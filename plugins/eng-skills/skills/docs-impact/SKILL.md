---
name: docs-impact
description: "Use before the final delivery of a branch - opening or updating its final pull request, handing it over, or when the user says the work is done - to check whether its changes affect the public documentation (README, user guide, API reference pages, a GitHub Pages site); also when asked what documentation a change, commit range or branch affects. Not for writing, revising or reviewing the documentation itself (that is technical-writing and the documentation-writer and documentation-reviewer agents)."
---

# Documentation impact

A branch changes code; the public documentation describes the code as it was. This skill finds which documentation
sections the branch makes wrong, incomplete or unreachable, and says what each one needs. **It never edits
documentation and never writes replacement text**: the report is the deliverable, and the fix is a separate,
offered step.

The scanner finds what shares a term with the diff. You add what it cannot see, then hand the result over.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill docs-impact`. If it prints a time,
call the same script before the final reply, for whatever reason: `end --skill docs-impact --started <that time>
--outcome <outcome>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error stopped it,
`not_run` when it could not start. If it prints nothing, there is no run to record.

## 1. Resolve the inputs

Read `.eng-skills/docs-impact.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives, and map the keys of its
YAML front matter to scanner options (keys and examples: [references/configuration.md](references/configuration.md)).
Keep the keys you do not know.

| Key | Option |
|---|---|
| `docs` | one `--docs` per glob (the doc set; default: README, `docs/`, `doc/`, top-level `*.md`) |
| `source`, `source_ref` | `--source <path or URL>` and `--source-ref <ref>` |
| `map` | one `--map "<code> => <docs>"` for each entry |
| `pages: off` | `--pages off` |

When there is no file, look for a `## Documentation` section in `AGENTS.md` or `CLAUDE.md`, the earlier form of these
settings. With one of the keys below in it, create the file from [assets/tailoring.md](assets/tailoring.md) with every
value: `Published as a whole` → `docs`, `Docs source: <path or URL>[@ref]` → `source` and `source_ref`, `Docs impact
map: <code> => <docs>` → an entry of `map`, `Docs pages` → `pages`. Do not edit the section. Tell the user that this
skill now reads the file, and that `technical-writing` still reads the other lines and `Published as a whole` in the
section until `.eng-skills/technical-writing.md` exists: the section can go when both files do. With no section the
defaults hold: create the file only when the user gives a setting or the defaults do not fit the project. The
file is committed with the project. When both exist, the file wins.

Base: the branch the pull request targets when the user or the project names it (`--base`); otherwise leave
`--base` out and the scanner uses origin's default branch, then `main`, then `master`.

Report path: the path the user names; otherwise `<session scratchpad>/docs-impact-report.md`.

## 2. Run the scanner

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/docs_impact.py" --repo . [--base main] [options from step 1] --out <report path>
```

- **Exit 0**: the report is written, possibly with "No documentation impact found."
- **Exit 2**: one line on stderr (bad argument, git or source failure, unresolvable base). Fix what it names
  (for a missing base, `git fetch origin <base>` as the hint says) and run again. If it still fails, tell the user
  the check could not run and why. **Never report "no impact" after an exit 2.**

What the report contains, and GitHub Pages detection: [references/github-pages.md](references/github-pages.md).

The scan is sized to the change: the script reads the diff against `--base` and does the matching (EFF-1, EFF-4),
and your judgment in step 3 covers only what it reports. Sections the diff does not reach are not checked here: the
fuller check is the same scan with `--base` at the previous release, before a release. Say which base you used.

## 3. Add the judgment the scanner cannot

Read the report, then `git diff <base>...HEAD` and the sections the report names. Append a `## Assessment`
section to the same report file with these parts, in order, each omitted when empty:

1. **Pending adjustments**: one line per impacted section, `path#anchor`: the adjustment and the concrete change,
   naming old and new values from the diff (`update`: replace `--currency-code` with `--currency`; `obsolete`:
   remove the `PAYMENTS_RETRY_LIMIT` variable, it no longer exists; `check`: re-read against the changed code).
2. **Missed by the scanner**: sections whose prose describes changed behaviour with no shared term, such as a
   default timeout, a status code, the order of steps, a limit. Give the section, the code change and why it is
   affected. Look at the sections nearest the changed code before declaring there are none.
3. **Struck as false positives**: report rows that need nothing, each with the reason (the term is a common word
   in that section, the change is internal, the section already says the new thing).
4. **Undocumented additions**: each new public element named the way a reader meets it - the full command line,
   the flag with its command, the HTTP method and route (`payctl refund`, not `refund`; `POST /v1/refunds`, not
   `refunds`) - the code file that defines it, the page where readers would look for it, and the statement that
   no existing page or section documents it. Its options and behaviour are the writer's to read from the code: do
   not list them.
5. **Navigation**: new pages missing from the site navigation, with their published URL, so readers cannot reach
   them from the menu.
6. **Verdict**: one sentence. When nothing is pending, missed, undocumented or missing from navigation, state that
   the branch has no impact on the public documentation.

Sections listed under "Already updated in this branch" are done unless the diff shows the edit is incomplete.

Naming old and new values is fine; a drafted sentence, paragraph or code block meant to be pasted into the
documentation is not. The writer drafts, from the report.

## 4. Present and offer

Reply with a short summary (counts by adjustment, the undocumented additions, the navigation gaps, the verdict) and
the report path. Then offer, without doing it:

- the `documentation-writer` agent, to make the changes, or
- the `documentation-reviewer` agent, for a quick review of the affected pages,

passing the report's `## Review context` list and your `## Assessment` as their starting context. Do nothing more
unless the user accepts; when the user cannot be asked, stop at the offer.

## Common mistakes

| Mistake | Instead |
|---|---|
| Editing a page or the site navigation "while you are there" | Report it; the documentation agents make the change on request |
| Writing the corrected paragraph into the report | Name the section, the adjustment and the old and new values |
| Treating a removed element as a rename (`update`) | A removal with no successor is `obsolete`: the text goes |
| Naming an undocumented addition by its internal symbol | Name it as the reader types or sees it |
| "No impact" because the scanner found nothing | Read the diff for prose-only impacts first; never after an exit 2 |
