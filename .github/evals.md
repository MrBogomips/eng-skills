# Evals

How to run the eval cases of a plugin and write their graders. Commands run from the plugin's folder, `plugins/<plugin>/`.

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
