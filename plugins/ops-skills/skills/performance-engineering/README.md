---
summary: Decides how fast a system has to be, measures it under the real load, and makes it faster on evidence - with one script that measures, tells a slowdown from noise and checks the limits.
---

# performance-engineering

Decides how fast each thing has to be, measures it under the load of the busiest moment, and makes it faster one proven
change at a time. One script measures, compares two versions and checks the limits before a release; a measuring tool
the project already has is kept. It can also review what is there against fixed rules, or describe it without judging.

## Why

Asked to speed something up, a model finds the slow query and proves the gain, with a program it writes on the spot and
throws away. The next change starts from nothing, nobody wrote down how fast is fast enough, and one bad night on a busy
server starts a hunt for a slowdown that never was. This skill writes the limits in one file, measures everything with
the same script, and says when a difference is only noise.

## Use cases

### Make something faster

- **Context:** the people who use a screen say it is slow.
- **Action:** ask to make it fast.
- **Result:** a measure before and after, with the spread and the number of runs, one change at a time, the same answers
  as before, and an objective that stays.

### Tell a slowdown from noise

- **Context:** last night's number is worse than the one before.
- **Action:** ask to find out why.
- **Result:** whether the numbers show a slowdown at all, and what would settle it, before anybody touches the code.

### Say how fast it has to be

- **Context:** nobody ever wrote down a limit, and the busy season is near.
- **Action:** ask to write it down so that it can be checked before each release.
- **Result:** objectives with percentile, limit, load and environment, marked as proposed until someone confirms them,
  and the commands that check them.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
The map takes forever to draw. Make it fast.
Is the new version of the import slower than the old one?
Set the response times our drivers can count on, and a way to test them.
Review how we measure performance.
```

The skill keeps the tool the project already measures with, such as a load generator, and writes its results in the
format of the samples. Without one, it copies its own script into the project. It copies nothing when you only ask
whether something is slower, or name the cause and ask for that repair alone. Run the script from the project's root,
with `--tailoring <path>` if the settings file is not in the default place:

```sh
python3 .ops-skills/scripts/performance.py objectives
python3 .ops-skills/scripts/performance.py measure old.csv     # with the last version running
python3 .ops-skills/scripts/performance.py measure new.csv     # with the new one
python3 .ops-skills/scripts/performance.py limits new.csv
python3 .ops-skills/scripts/performance.py compare old.csv new.csv
```

Run the last four before a release, on a quiet machine with the system and its data, both versions on the same day.

The words it uses: percentile 95 at 800 ms means that 95 answers of 100 arrive within 800 ms. A run is one series of
requests, and the median is the middle one of the runs. The spread is the lowest and the highest.

## Configuration

The keys are in the YAML front matter of `.ops-skills/performance-engineering.md`, or of the path the project's
`AGENTS.md` / `CLAUDE.md` gives. The skill creates the file when it sets objectives or looks for what is slow. A
comparison of two versions, the repair of a cause you name, a review or a description does not create it. The file is
committed with the project.

| Key | What it sets |
|---|---|
| `base_url`, `hosts` | the address `measure` calls, and the other machines it may call; never list production |
| `objectives` | for each thing people wait for: percentile, limit, load and environment, and the paths and requests to send |
| `proposed` | the values nobody confirmed |
| `known` | findings that were there already: printed, but only new ones fail; a limit that is passed or a slowdown needs an accepted decision too |

With the environment variable `HARNESS_TRACE_DIR` set to the absolute path of a folder, each run of the skill and of its
script adds a line to `ops-skills.jsonl` there. Without it, nothing is written.

## Inputs and outputs

- **Settings file**: `.ops-skills/performance-engineering.md`, written by the skill, see
  [Configuration](#configuration).
- **Script**: `.ops-skills/scripts/performance.py`, copied when the project has no measuring tool.
- **Samples**: CSV files with `name,run,ms`, which other tools can write too. They are not committed.
- **[Commands](references/checks.md)**. Exit 0 passed, 1 failed, 2 not run.

  | Command | Does | Fails when |
  |---|---|---|
  | `objectives` | reads the objectives | one lacks its percentile, limit, load or environment, or there is none |
  | `measure` | sends the requests and writes the times to a file | never: exits 2 on an error, a redirect or an answer that is too small |
  | `limits` | compares the samples with the limits | the median of the runs is over the limit |
  | `compare` | compares the samples of two versions | the second is slower by more than its runs vary, and by 5% or more |

- **Changes**: the code that is slow, one step at a time, and the project's release steps, with the commands to run.
- **Decisions**: offered to the project's register; without one they stay in the settings file.
- **Review**: findings with [rules](references/rules.md) `OPS-P1` to `OPS-P8`, fixed severities, and a closing block a
  script can read. It writes nothing in the project and puts no load on anything.
- **Survey**: a report in a fixed shape, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the script.
- Optional: the `adr` skill of `eng-skills`, to record the decisions.
- For `measure`, the system running on your machine or on a test system you name.

## Limitations

- It refuses other machines unless you list them, and cannot tell that a local address leads to production.
- It is about time. Memory and cost come in only when they are the cause of a wait.
- `measure` sends GET requests without signing in. Anything else is timed with another tool, in the same file format.
- `limits` and `compare` need five runs. With fewer they say that nothing can be told.
- "No difference shown" does not mean that there is none: a small one needs more runs or a quieter machine.
- It does not cover the page speed of public sites or the time a pipeline takes.

## Related skills

- **Pairs with**: [`observability`](../observability/README.md): collects what happens in production and sets the objectives watched there.
- **Pairs with**: [`release-rollout`](../release-rollout/README.md): takes a version to users in steps once it meets its limits.
- **Pairs with**: [`resilience`](../resilience/README.md): sets the time limits on calls.
- **Alternative**: [`delivery`](../delivery/README.md): for a pipeline that is slow.
- **Pairs with**: [`adr`](../../../eng-skills/skills/adr/README.md): records the choices as decisions, when `eng-skills` is installed.
- **Reviewer**: [`delivery-reviewer`](../../agents/delivery-reviewer.md): reviews objectives and measurements, read-only, and puts no load on anything.
