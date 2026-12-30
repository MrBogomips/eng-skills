# AGENTS.md

This file provides guidance to coding agents working in this repository. `CLAUDE.md` is a symbolic link to it.

## Project

This repository hosts four Claude Code **plugins**, each in its own folder of `plugins/`, installed and released on
its own:

- `eng-skills`: engineering work, such as technical writing, architecture decisions, domain-driven design and APIs.
- `ui-skills`: the frontend flow, with a trial project in `trial/`.
- `sec-skills`: technical security decisions.
- `ops-skills`: platform and operations work.

The product is skill content (Markdown instructions plus any bundled references and scripts), not an application:
there is no build step. A plugin's own `AGENTS.md`, when it has one, adds what holds only in its folder.

## Repository layout

- `plugins/<plugin>/`: one plugin, complete: an installation copies this folder alone, so nothing in it may depend on
  a file outside it.
- `site/`: the documentation site, one section per plugin. See `site/README.md`.
- `drafts/`: working documents, see below.
- `.github/workflows/ci.yml`: the checks of the plugins. A change to one plugin runs that plugin's jobs; a change to a
  shared file, or to a path nobody declared, runs them all, and so does every push to `main`.
  `.github/scripts/changes.py` decides, with its tests beside it. `ci-ok` is the check to require.
- `.github/scripts/write-traces.sh`: the traced scripts CI runs for each plugin. A new plugin adds its own there, and
  its test job in `ci.yml` and in the `needs` of `ci-ok`.

## Plugin layout

Each plugin follows the standard Claude Code structure:

- `.claude-plugin/plugin.json`: plugin manifest (name, version, description). The version here is the
  plugin's release version. The scripts that write traces repeat it in a constant, and unit tests keep the two
  equal: raise both together. In `eng-skills` they read it from the manifest: raise it there alone.
- `skills/<skill-name>/SKILL.md`: one directory per skill. The YAML frontmatter `name` must match the
  directory name; `description` is what triggers the skill, so it states *when* to use it, not just
  what it does. A skill that needs more than the least capable model declares it under
  `metadata.minimum-model` (a capability class, such as `Sonnet class or above`) and says so in its
  first step.
- `skills/<skill-name>/references/`, `scripts/`, `assets/`: optional supporting files, loaded on demand
  and referenced by relative path from `SKILL.md`. Keep `SKILL.md` lean and push detail here. Invoke
  bundled scripts through their interpreter (`python3 scripts/x.py`), never by bare path.
- `agents/<agent-name>.md`: subagents shipped with the plugin (frontmatter `name`, `description`, `tools`).
  An agent built for a specific task also declares `model`, the least capable model that does the task
  well (`sonnet`, `opus`), and `effort` when the task needs a given level.
- `tests/`: unit tests for bundled scripts (standard-library `unittest`).
- `evals/`: eval cases for `claude plugin eval` (default location).
- `filierai.yml`: the plugin's declaration of the shared interface contract: contract, principles and taxonomy
  versions, skills and their capabilities. Add or change a skill and its declaration in the same pull request.
- `PRINCIPLES.md`: generated copy of the shared principles, one per plugin because each is installed alone. Never edit
  it by hand: regenerate it from the `filierai-hub` release of the plugin's contract (see Commands).

Skills and agents are generic: no project names, client names or project-specific identifiers.

The repository is public and in English: no client names, local paths, internal decision identifiers or working notes
in files, commits or pull requests, and no attribution to AI tools or models. A plugin works on its own: it neither
depends on nor names a tool that consumes its output; from that family, only `filierai-hub` and `filierai.yml` may be
named.

Skills are methodological: they carry a method, and each project tailors it. The tailoring lives in one
file per skill, `.<plugin>/<skill-name>.md` (such as `.eng-skills/adr.md`) at the target project's root,
committed with the project; each skill that creates one says so, in its `SKILL.md` and its README, with the sentence "The
file is committed with the project." The skill reads only its own file, creates it from a template in its `assets/` when
it sets something up, designs or writes, never for a review (`cicd-pipelines` excepted), and asks the user for the values
it cannot find. A review can offer the file, and creates it only if the user agrees. A skill that works without one
(`docs-impact`, `design-simplifier`) creates it only when there is a setting to keep. A skill that only reads what
another one writes (`domain-kb-read`) reads that skill's file and never creates it. A project can move the folder with
one line in its `AGENTS.md`. Other project facts (where documents live, editorial rules) still come from the project's
`CLAUDE.md` / `AGENTS.md`.

## Commands

From the plugin's folder, `plugins/<plugin>/`:

```sh
claude plugin validate . --strict        # validate the manifest and every skill/agent/command
claude --plugin-dir .                    # start a session with this plugin loaded from the working tree
claude plugin details <plugin-name>      # component inventory and projected token cost
claude plugin eval .                     # run the eval suite (with a no-plugin baseline arm)
claude plugin eval . --case '<glob>'     # run a single eval case or a subset
python3 -m unittest discover tests       # unit tests for bundled scripts (each plugin's AGENTS.md says if it differs)
python3 -m unittest tests.test_scan_leaks.GoTest.test_package_doc_comment   # a single test
python3 -m coverage run -m unittest discover tests && python3 -m coverage report
pipx run --spec git+https://github.com/MrBogomips/filierai-hub@<release> filierai-hub check plugin --root .
pipx run --spec git+https://github.com/MrBogomips/filierai-hub@<release> filierai-hub generate principles --out PRINCIPLES.md
```

`<release>` is the hub release that carries the contract the plugin declares in `filierai.yml`, as
`.github/scripts/hub_release.py` says: `v0.4.1` for contract 0.5.

From the repository root:

```sh
python3 -m unittest discover .github/scripts   # tests of the scripts CI uses
claude plugin tag plugins/<plugin>             # create the {name}--v{version} release tag, on main after the merge
```

Run evals from the plugin's folder with `--no-publish` (reports stay local). The cases write files and use the
scanner, so they need `--scaffold --allow-tools Bash Write Edit`:

```sh
claude plugin eval . --scaffold --allow-tools Bash Write Edit --no-publish --trust-plugin --runs 1
```

Evals run with an empty home, and a version manager's `node` shim on `PATH` (Volta's, in `~/.volta/bin`) then finds no
toolchain. It takes the next `node` on `PATH`, which is the shim again, and starts copy after copy. Symptom: a `node`
command that never returns, thousands of processes, then `Node is not available` with `Resource temporarily
unavailable` in Volta's log; every skill that runs a script triggers it. Remedy: leave the shim's folder out of `PATH`,
so that `node` is a real binary:

```sh
PATH=$(echo "$PATH" | tr ':' '\n' | grep -v '/\.volta/bin' | paste -sd: -) claude plugin eval . ...
```

Regex graders must target what the guidance forbids, not words a correct answer may also use (a rejected
alternative named with its reason is not history).

Eval grader syntax (not in `--help`):

- `--case` takes `*` and `?` only: `[..]` and `{..}` match nothing. Run one case per call to select several.
- Regex graders: flags go in `flags: "im"`; inline `(?i)` is rejected.
- LLM graders read a file with `focus: {source: file, path: ...}`; `target:` is refused and `focus: files` shows
  the judge only the paths.
- `tool_used` counts one tool: an agent with the shell may write files with it, and a grader on `Write` then sees nothing.
  A case graded on what is written leaves Bash out of `allowed_tools`. Regex graders also take `target: trace`.
- One criterion per LLM grader, and `--judge-model sonnet` for judgments on content: compound criteria get
  unstable votes. Prefer a regex when the rule is checkable.
- `--keep-temp` keeps the traces: read the agent's real output before blaming the skill or the grader.
- LLM grader `focus` also takes the bare values `trace` (the run's tool calls, not just the final message) and
  `last_message` (the default).
- Skill invoked: `type: tool_used`, `tool: Skill`, `input_match: '"skill"\s*:\s*"(?:[\w-]+:)?<skill>"'`, `min: 1`;
  not invoked: `min: 0`, `max: 0`. Add `arm: both`, or the default with/without ablation leaves it unscored.
- Grader types are `regex`, `tool_used`, `tool_order`, `file_exists`, `llm` and `baseline`: there is no command
  grader. Checks that need to execute the agent's work, such as which CI jobs run for a changed path, use
  `python3 tests/eval_tools/probe_scope.py <kept-dir> <changed-path>...` on `--keep-temp` directories. Two caveats:
  its verdicts are invalid on detectors that take the refs as arguments and print a bare job list (the shape the
  `cicd-pipelines` skill teaches), so read those detectors instead; and it executes the agent-written scripts on the
  host, so read each one before probing it.
- A kept run's work directory is `<kept>/sealed/home/cwd`, after `chmod 700 <kept> <kept>/sealed`; never run git inside it.
- Bash may fail to start in the eval sandbox (`E2BIG`): a case that needs a shell step, such as `git mv`,
  then fails for the environment, not the skill. Check the trace before changing the skill.
- Trigger tests: run the real plugin (`claude -p --plugin-dir .`, one fresh session per request).
  skill-creator's `run_eval` registers the skill as a temporary command and never triggers a plugin skill.

## Authoring skills

Create a skill with `bogoskills:skill-new` (plugin `bogoskills@mrbogomips`): it runs the value gate and the
baseline first, then hands the writing to Anthropic's official tools, `skill-creator` for the skill, its
evals and its trigger tests, and `plugin-dev` (`claude-plugins-official`) for agents, hooks, commands and
the plugin structure. Check the result with `bogoskills:skill-check` and with `plugin-dev`'s
`skill-reviewer` and `plugin-validator` agents before a release. Revise an existing skill with
`skill-creator`, eval first.

Whatever the tool, the test comes first: write the eval or pressure test, confirm the baseline fails
without the skill, then write the skill. For a discipline skill, add pressure tests: rule T5 (pressure for
discipline skills) of the `bogoskills` authoring rulebook.

- Each deliverable is a skill, plus agents where a separate context helps, such as a writer/reviewer pair for
  independent review.
- Examples in a skill come from a different domain than its test scenarios, so tests measure the rules, not
  recall of the example.

## Working documents

- `drafts/` (committed): plans, decision logs and design notes for skills under development. Working material,
  never authoritative for users.
- `plugins/<plugin>/` (authoritative): the shipped content and its public description. `README.md` at the root
  presents the repository.
- Anything else AI-generated stays in the session scratchpad.

## Git / PR Working Policy
- Worktree usage: disabled
- Worktree location: n/a
- Base branch: main
- Recorded on: 2026-11-18
