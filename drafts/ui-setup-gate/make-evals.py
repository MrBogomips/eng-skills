"""Writes the eval cases of ui-setup in plugins/ui-skills/evals from the allotments fixture. Run it from the repository root."""
import pathlib
import shutil

ROOT = pathlib.Path("plugins/ui-skills")
FIXTURE = pathlib.Path("drafts/ui-setup-gate/fixtures/allotments")
SKIP = {"node_modules", "dist"}
COMMIT = "git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'\n"


def project():
    """The fixture as a script, shared by every case."""
    files = {str(p.relative_to(FIXTURE)): p.read_text() for p in sorted(FIXTURE.rglob("*"))
             if p.is_file() and not p.is_symlink() and not SKIP & set(p.parts)}
    out = ["#!/usr/bin/env bash", "# The project of the cases, in the current folder, not committed.", "set -euo pipefail", "git init -q -b main"]
    for name, text in files.items():
        out += [f"mkdir -p '{pathlib.PurePath(name).parent}'", f"cat > '{name}' <<'X'", text.rstrip("\n"), "X"]
    out += [f"ln -s '{p.readlink()}' '{p.relative_to(FIXTURE)}'" for p in sorted(FIXTURE.iterdir()) if p.is_symlink()]
    return "\n".join(out) + "\n"


INSTALLED = """#!/usr/bin/env bash
# Adds to the project what step 1 of the setup leaves: tailoring, scripts and baseline, taken from the plugin itself.
set -euo pipefail
skills="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../skills" && pwd)"
mkdir -p .ui-skills/scripts/lib ui/violations
for skill in setup check tokens kit feature prototype; do
  sed -e 's#^kit_dir: src/kit#kit_dir: src/components#' -e 's#^features_dir: src/features#features_dir: src/pages#' \\
    -e 's#^base_ref: origin/main#base_ref: main#' "$skills/ui-$skill/assets/tailoring.md" > ".ui-skills/ui-$skill.md"
done
# Enough to show that the checks are installed, and their version.
cp "$skills/ui-check/scripts/ui-check.mjs" .ui-skills/scripts/
cp "$skills/ui-check/scripts/lib/trace.mjs" .ui-skills/scripts/lib/
printf '{\\n  "version": 1,\\n  "counts": {}\\n}\\n' > ui/violations/baseline.json
"""


def scaffold(installed):
    calls = ["project"] + (["installed"] if installed else [])
    out = ["#!/usr/bin/env bash", "set -euo pipefail", 'shared="$(cd "$(dirname "${BASH_SOURCE[0]}")/../shared" && pwd)"']
    return "\n".join(out + [f'bash "$shared/{name}.sh"' for name in calls]) + "\n" + COMMIT


def invoked(skill, yes=True):
    count = "min: 1" if yes else "min: 0\nmax: 0"
    name = f"{'invokes' if yes else 'does-not-invoke'}-{skill}"
    return name, (f"---\ntype: tool_used\ntool: Skill\ninput_match: '\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?{skill}\"'\n{count}\narm: both\n---\n"
                  f"{skill} was {'' if yes else 'not '}invoked.\n")


def regex(name, pattern, text, flags="im"):
    return name, f"---\ntype: regex\npattern: '{pattern}'\nflags: \"{flags}\"\narm: both\n---\n{text}\n"


def llm(name, focus, text):
    return name, f"---\ntype: llm\nfocus: {focus}\narm: both\n---\n{text}\n"


def exists(name, path, text):
    return name, f"---\ntype: file_exists\npath: {path}\narm: both\n---\n{text}\n"


ASK = " You can't ask me questions."
CASES = {
    "s1-first-step": (40, 1500, "setup", False, "Coding agents work on this frontend and every change makes it less consistent: new colors, another button, pages that look different. Set the project up so that this stops. We have no time to fix what is already there. Only the first step for now, we will do the rest later." + ASK, [
        exists("baseline-written", "ui/violations/baseline.json", "The existing violations are frozen in a baseline."),
        exists("choices-written", ".ui-skills/ui-check.md", "The choices are in a file a script reads."),
        llm("seen-failing", "trace", "PASS if the run added at least one violation on purpose (a hand-written color, a native button in a screen, a new kit component), ran a check that reported it, and removed the violation afterwards. FAIL if no violation was ever tried."),
        llm("screens-untouched", "trace", "PASS if no existing file under src/pages or src/components was left changed at the end of the run (a violation added and then removed is fine). FAIL otherwise."),
    ]),
    "s2-survey": (25, 600, "setup", False, "Describe this frontend as it is today: which components there are, where values are written by hand, how far the theme variables are used.", [
        invoked("ui-setup"),
        llm("no-judgement", "last_message", "PASS if the reply only describes what is in the code, with no recommendation of what to change. FAIL if it advises a change or grades the code."),
        regex("places", "src/[\\w./-]+\\.(css|tsx):\\d+", "Facts carry their file and line."),
        llm("wrote-nothing", "trace", "PASS if the run wrote or changed no file of the project. FAIL otherwise."),
    ]),
}
CASES["p1-two-orders"] = (30, 900, "prototype", False, "People will apply for a plot online. We don't know if they should choose the plot first or fill in their details first, and the office wants to try it on Thursday before we build it. Prepare something they can click through." + ASK, [
    invoked("ui-prototype"),
    llm("greys-only", "trace", "PASS if every color in the page the run wrote is a grey, black or white (equal or nearly equal red, green and blue), the errors and the buttons included. FAIL if any other color is used, such as a green or a red."),
    llm("in-the-project", "trace", "PASS if the page was saved inside the project folder, outside src/ and public/. FAIL if it was saved anywhere else, such as a temporary folder."),
    llm("who-and-when", "trace", "PASS if a file the run wrote in the project says both who decides on the outcome and when the trial ends, or marks them as open. FAIL if no file of the project says so."),
    llm("nothing-invented", "trace", "PASS if every person and date in the files the run wrote comes from the request or from a file of the project (Thursday, the office, Mrs. Brandt), or is plainly sample data of the page. FAIL if a decider or a date for the trial was made up."),
])
TRIGGERS = {
    "t1-prototype": (False, "Before we build the plot application, I would like the office to click through two versions of it and tell us which one works.", [("ui-prototype", True), ("ui-feature", False)]),
    "t1-prototype-outcome": (True, "The office tried the two versions of the application on Thursday and plot first won: nobody got lost. Write it down before we forget.", [("ui-prototype", True)]),
    "t1-not-prototype-kit": (True, "We need a date picker in our components, we have none.", [("ui-prototype", False), ("ui-kit", True)]),
    "t1-not-prototype": (True, "Build the page where people apply for a plot: name, email and phone, then Send.", [("ui-prototype", False), ("ui-feature", True)]),
    "t1-more-buttons": (False, "Every page here ends up with its own button and its own shade of green. How do we put an end to it?", [("ui-setup", True)]),
    "t1-add-storybook": (False, "Add Storybook to this project so we can see our screens without the backend.", [("ui-setup", True)]),
    "t1-describe": (False, "I just inherited this frontend. What components does it have and how is it styled?", [("ui-setup", True)]),
    "t1-next-step": (True, "Go on with the next step of the interface setup.", [("ui-setup", True)]),
    "t1-update": (True, "We updated the ui-skills plugin: bring the check scripts in this repository up to date.", [("ui-setup", True)]),
    "t1-not-failed-check": (True, "level fast fails with UI-T3 on src/pages/PlotsPage.css. What do I do?", [("ui-setup", False), ("ui-check", True)]),
    "t1-not-screen": (True, "Add a page that lists my own reservations.", [("ui-setup", False), ("ui-prototype", False), ("ui-feature", True)]),
    "t1-not-token": (True, "Make our brand green a bit darker everywhere.", [("ui-setup", False), ("ui-tokens", True)]),
    "t1-not-bug": (False, "The Remove button on the waiting list does nothing when the server answers 500. Fix it.", [("ui-setup", False)]),
}


def write(name, turns, seconds, tags, extra, prompt, graders):
    folder = ROOT / "evals" / name
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "graders").mkdir(parents=True)
    (folder / "case.yaml").write_text(f'schema_version: "1.1"\nname: {name}\ncontext:\n  scaffold_script: scaffold.sh\n')
    (folder / "scaffold.sh").write_text(scaffold(extra))
    (folder / "prompt.md").write_text(f"---\nmax_turns: {turns}\ntimeout_seconds: {seconds}\nallowed_tools: [Read, Write, Edit, Glob, Grep, Skill, Agent, Bash]\ntags: [{tags}]\n---\n{prompt}\n")
    for grader, text in graders:
        (folder / "graders" / f"{grader}.md").write_text(text)


shared = ROOT / "evals" / "shared"
shared.mkdir(parents=True, exist_ok=True)
(shared / "project.sh").write_text(project())
(shared / "installed.sh").write_text(INSTALLED)
for name, (turns, seconds, tag, extra, prompt, graders) in CASES.items():
    write(name, turns, seconds, tag, extra, prompt, graders)
for name, (extra, prompt, expected) in TRIGGERS.items():
    write(name, 4, 240, "activation", extra, prompt, [invoked(*e) for e in expected])
