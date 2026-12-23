---
name: supply-chain
description: "Surveys and checks where a project's code comes from, for NuGet, Maven and Gradle: direct dependencies with version, source and license, pinned versions, declared package sources, SDK or build tool version, with checks that run in CI and repeat what a vulnerability tool the project chose reports. Use to list or inventory dependencies, check that versions are pinned and come only from approved sources, add a package source or repository, ask about vulnerable packages, or set up supply chain checks. Not for SBOMs, license compliance, CI action pinning, or flaws in the project's own code."
metadata:
  minimum-model: Sonnet class or above
---

# Supply chain

Needs a model of Sonnet class or above. On a less capable model, tell the person before going on.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the project's
root. The script does the reading: run it and deliver what it prints, do not redo its work by hand.

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/supply_chain.py" skill-run    # first call of a run: prints a stamp
python3 "${CLAUDE_SKILL_DIR}/scripts/supply_chain.py" survey       # describe, no judgement
python3 "${CLAUDE_SKILL_DIR}/scripts/supply_chain.py" config       # validate the tailoring
python3 .sec-skills/scripts/supply_chain.py check <check-id>           # one check, see references/checks.md
python3 .sec-skills/scripts/supply_chain.py select --since <ref>       # which checks a change needs
python3 "${CLAUDE_SKILL_DIR}/scripts/supply_chain.py" skill-run --since <stamp> --outcome ok|failed|not_run   # last call
```

Open every run of this skill with `skill-run` and close it with the last line, also when the work stops halfway: `ok`
when you delivered what was asked, findings included, `failed` when you stopped halfway, `not_run` when you could not
start. It records the run where `HARNESS_TRACE_DIR` points (names, times and outcome only). When the first call says
there is no trace folder, skip the last one.

Which section applies: "list what we use" is a survey (2); "are our dependencies under control?" is a run of the checks
(3); "make CI fail when…" is a setup (1), then the checks; a new source, or an exception, is a decision (4).

The script reads NuGet, Maven and Gradle. Other ecosystems it finds are listed as not covered; never fill the gap from
memory. Gradle build files are programs, and the script reads them without running them: what it cannot make out it
reports, with its line.

## 1. Tailoring, scripts and CI

Read `.sec-skills/supply-chain.md`, or the path the project's `AGENTS.md` or `CLAUDE.md` gives: then pass it with
`--tailoring`, in CI too. The values the checks read are the keys of its YAML front matter; the body is notes for
people. If the file holds its values in an earlier form (no front matter, or keys in a block of the body), rewrite it
with those values as front matter keys, show the diff and tell the person. Whenever you rewrite it, keep every value,
the notes and the keys you do not know.

If the file is missing, propose it from [assets/supply-chain.md](assets/supply-chain.md), and ask the person, in one
message with a recommendation for each, what the project does not show. When nobody can answer, go on with the
recommendation, write it under "To confirm" in the file and list it in your reply.

- `sources`: the sources the project declares today, from the "Package sources" table of the survey. The public home of
  an ecosystem (nuget.org, Maven Central, the Gradle Plugin Portal, Google's repository for Android) is `origin: setup`.
  Any other is one a person must allow by name: until then leave it out, so that `declared-sources` keeps failing on it,
  and say what the project takes from it, or that nothing you found needs it. `mavenLocal()` is never an entry.
- `pinning`: `lock-file` when the project commits lock files, or for a Gradle project that wants a vulnerability tool,
  which needs them; `exact-version` otherwise. SEC-S1 of [references/rules.md](references/rules.md) has the trade-offs.
- `sdk_roll_forward`, .NET only: the value in `global.json` (`patch` if absent).
- `vulnerability_command`: the scanner the project or its CI already runs; if none, recommend one that reads its files,
  see [references/checks.md](references/checks.md). Without an answer leave it `null`: the check stays `not run`, and you
  say so. To fill `vulnerability_proof`, declare a package with a known vulnerability in a scratch copy, in the way the
  project declares its own, run the check there and write the date, the package and what the tool reported. Never
  write a proof you have not seen.

Copy the `.py` files of [scripts/](scripts/) into `.sec-skills/scripts/`. If that folder holds a `sec_common.py` with
another `SCRIPT_VERSION`, or a `supply_chain.py` from before there was one, propose updating the scripts of every
sec-skills skill the project uses, and copy nothing until the person agrees: they share the folder, and scripts of
different releases stop. Then run `config`, which fails on a value it cannot use and lists what nobody chose yet.

Then run the checks, and correct what the request covers. Asked to fix the versions, write for each open one the version
that the build resolves today, which changes nothing in what runs, and say which; an upgrade, a removed package or a
removed repository is a change of its own: propose it.

For CI, propose one step per check, through the project's own CI conventions or skill when it has one, so that each
keeps its own exit status. On a pull request a step runs when `select` says so; on every push to the integration branch
and on a schedule (for example nightly) all of them run. Do not filter the workflow with `paths:`: a required check
would then wait forever on a pull request that touches none of them. Add `known-vulnerabilities` only once a tool is
chosen and its CI step installs one fixed version of it: until then it would fail every run. Findings that stay open
would block every pull request: say it, and let the person choose between fixing them first and adding the step later.
Propose required owners for `.sec-skills/` and the decisions: who changes them changes the checks.

The tailoring chooses variants; it never silences a rule. When a finding is unwelcome, the way out is a fix or a
decision accepted by a person, not an edit of the tailoring.

## 2. Survey

Run the survey. Licenses come from the local package caches: when rows say `not read (not in the local package cache)`,
offer to restore or build the project and run the survey again.

Deliver the report as printed, with its "Not covered" section first; in the reply, unless a file was asked for
(`--out <path>`). A `managed` version is set by a BOM, a platform or a parent that the script does not read: leave it
so, or give the version the project's own build prints, and say which command printed it.

A survey describes: add no findings, severities, latest versions, vulnerabilities or advice, and do not list CI actions
or base images. In one closing sentence, say that the checks are what judges it.

## 3. Checks

Run every check of [references/checks.md](references/checks.md) from the project root, each with its own command,
from this skill's folder with `--root <project>` when the project has no copy of the scripts. Without a tailoring, they
print `not run`: to answer a question about the project as it is, put a tailoring in a scratch folder, with only the
public homes the project uses in `sources`, run the checks on a scratch copy of the project, and say that this is what
they were compared with. Write nothing in the project unasked.

Report each outcome with the words the script prints: `failed`, `no findings on the rules verified`, or
`not run: <reason>`. Give the findings tables as printed, then what the checks did not cover, then propose fixes as
diffs. Never write "passed", "green", "secure" or an overall verdict, and never count a check that did not run as clean.

`known-vulnerabilities` starts a command written in the project under review: in a project that is not the person's own,
leave it out, and report it as `not run: it executes the project's command`, unless they have seen it and agreed.

When the person asks about vulnerabilities and no tool is chosen, say that the check did not run. You can still look the
packages up once, with a scanner that is installed or in a public advisory database: name the source and the date, send
only names and versions of public packages, and keep the result apart from the checks. Never list vulnerabilities, or
their absence, from memory.

On a pull request, run `select --since <base>` first: a check it leaves out is reported as not run, never as clean. A
defect that the full run finds after `select` left the check out is a scope miss: report it as such, with the path the
selection missed.

## 4. A new package source, or an exception

A new source is a decision, not an edit. Before adding it to the build:

1. Offer to record the decision as proposed, with the reason and the alternatives, in the decision register of an
   installed plugin that keeps one (for example an ADR); without one, propose a file in `decisions_dir` with the keys
   that [references/checks.md](references/checks.md) lists. A person accepts it, never this skill.
2. Once they have said so, record `accepted`, add the source to the build and to `sources` with `origin: added` and the
   decision's identifier in `decision`.
3. With two or more sources, say in the same change which packages each one serves (SEC-S4), then run
   `declared-sources`.

An exception to a rule follows the same path: a decision a person accepted, listed under `exceptions`. For an advisory,
propose a date in `until`.
