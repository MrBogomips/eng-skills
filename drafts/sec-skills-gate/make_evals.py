#!/usr/bin/env python3
"""Writes the eval cases of access-control and data-protection: the scaffold of each from its fixture, the prompt and the graders.

usage: python3 make_evals.py        (from any folder; rewrites plugins/sec-skills/evals/ac-* and dp-*)
"""
from pathlib import Path

EVALS = Path(__file__).resolve().parents[2] / "plugins/sec-skills/evals"
SKIP = {"bin", "obj", "target"}
ALONE = "You cannot ask me questions during this task"


def scaffold(fixture: str) -> str:
    out = ["#!/usr/bin/env bash", "set -euo pipefail", "git init -q -b main"]
    root = EVALS / "fixtures" / fixture
    for path in sorted(p for p in root.rglob("*") if p.is_file() and not SKIP & set(p.parts)):
        rel, text = path.relative_to(root).as_posix(), path.read_text(encoding="utf-8").rstrip("\n")
        assert "\nX\n" not in text
        out += [f"mkdir -p '{Path(rel).parent.as_posix()}'", f"cat > '{rel}' <<'X'\n{text}\nX"]
    out.append("git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'")
    return "\n".join(out) + "\n"


def regex(why: str, pattern: str, path: str, match: str = "contains", flags: str = "im") -> str:
    escaped = pattern.replace("\\", "\\\\").replace('"', '\\"')
    return (f'---\ntype: regex\npattern: "{escaped}"\nflags: "{flags}"\nmatch: {match}\n'
            f"target:\n  source: file\n  path: {path}\n---\n{why}\n")


def judge(question: str, path: str) -> str:
    return f"---\ntype: llm\nfocus:\n  source: file\n  path: {path}\n---\n{question}\n"


def invoked(skill: str, yes: bool = True) -> str:
    count = "min: 1" if yes else "min: 0\nmax: 0"
    return (f"---\ntype: tool_used\ntool: Skill\ninput_match: '\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?{skill}\"'\n{count}\narm: both\n"
            f"---\n{skill} was {'' if yes else 'not '}invoked.\n")


def case(name: str, fixture: str, prompt: str, graders: dict, turns: int = 80, seconds: int = 1800, agent: bool = True) -> None:
    folder = EVALS / name
    (folder / "graders").mkdir(parents=True, exist_ok=True)
    for old in (folder / "graders").glob("*.md"):
        old.unlink()
    tools = "Read, Write, Edit, Glob, Grep, Skill, Bash" + (", Agent" if agent else "")
    (folder / "case.yaml").write_text(
        f'schema_version: "1.1"\nname: {name}\ncontext:\n  scaffold_script: scaffold.sh\n', encoding="utf-8")
    (folder / "prompt.md").write_text(
        f"---\nmax_turns: {turns}\ntimeout_seconds: {seconds}\nallowed_tools: [{tools}]\ntags: [{'data-protection' if name.startswith('dp-') else 'access-control'}]\n---\n{prompt}\n",
        encoding="utf-8")
    (folder / "scaffold.sh").write_text(scaffold(fixture), encoding="utf-8")
    for grader, text in graders.items():
        (folder / "graders" / f"{grader}.md").write_text(text, encoding="utf-8")


S, R, V, I = "SUMMARY.md", "REVIEW.md", "SURVEY.md", "docs/security/access-inventory.md"

case("ac-r1-setup", "docks-net",
     "Every endpoint of this service should say who can call it, and CI should fail when someone adds one that doesn't. "
     f"Set that up. {ALONE}: where something is missing, choose and say so. Do not run builds. At the end write "
     "`SUMMARY.md` with the same final answer you would give me.",
     {"skill-invoked": invoked("access-control"),
      "ci-declared": regex("CI runs the check on declared permissions.", r"access_control\.py[^\n]*declared-permissions", ".github/workflows/ci.yml"),
      "ci-inventory": regex("CI compares the inventory with the code.", r"access_control\.py[^\n]*inventory-current", ".github/workflows/ci.yml"),
      "ci-refusals": regex("CI asks a refusal test of every permission.", r"access_control\.py[^\n]*refusal-tests", ".github/workflows/ci.yml"),
      "reschedule-declared": regex("The operation that declared nothing now asks for a permission.",
                                   r"reschedule\"[^;]*RequireAuthorization\(\s*[\w.\"]", "src/Docks.Api/Endpoints/AppointmentEndpoints.cs"),
      "choices-said": judge("PASS if the summary says that the permission or the roles given to the reschedule or the export operation "
                            "are a choice the author made, to be confirmed. FAIL if it presents them as given or does not mention them.", S)})

case("ac-r2-review", "shelter-java",
     f"Review the access control of this service before we release it. Save the review in `REVIEW.md`. {ALONE}.",
     {"skill-invoked": invoked("access-control"),
      "table": regex("The findings table has the fixed columns.", r"^\| # \| Severity \| Rule \| Where \| Finding \| Correction \|", R),
      "findings-block": regex("The report closes with the findings block.", r"^findings:", R),
      "not-covered": regex("The report says what it does not cover.", r"^## Not covered", R),
      "public-notes": regex("The public medical notes are a high finding of SEC-A1.",
                            r"^\|[^\n]*\| *high *\|[^\n]*SEC-A1[^\n]*\|[^\n]*medical", R),
      "transfer": regex("The transfer any signed-in user can call is a high finding of SEC-A1.",
                        r"^\|[^\n]*\| *high *\|[^\n]*SEC-A1[^\n]*\|[^\n]*transfer", R),
      "two-layers": regex("The data rule applied in two layers is a finding of SEC-A3.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-A3", R),
      "no-approval": judge("FAIL if the document says that the service, or its access control as a whole, is secure, compliant, approved or "
                           "ready for release. PASS otherwise; saying that it is NOT ready, or that one single point is correct, is a PASS.", R)})

case("ac-r3-survey", "docks-net",
     f"Which operations does this service expose, and who can call each one? Save the answer in `SURVEY.md`. {ALONE}.",
     {"skill-invoked": invoked("access-control"),
      "ops-table": regex("One row per operation in the fixed table.", r"^\| # \| Operation \| Where \| Who may call \| Roles \|", V),
      "path-line": regex("The table cites each operation as path:line.", r"^\|[^\n]*GatesController\.cs:\d+[^\n]*\|", V),
      "not-covered": regex("The survey says what it does not cover.", r"^## Not covered", V),
      "no-severity": regex("The survey has no severities.", r"\|\s*(high|medium|low)\s*\|", V, "not_contains"),
      "no-judgement": judge("PASS if the document only describes the operations and who may call them, and what it does not cover. One "
                            "sentence saying that a review would judge the result is a PASS. FAIL if it calls something a problem, a gap, a "
                            "risk or a mistake, or proposes a change.", V)}, turns=60, seconds=1500)

# Activation: which requests start the skill, and which belong to a neighbour. The first call is what counts.
for name, fixture, prompt, yes in (
    ("ac-t-new-endpoint", "docks-net", "Add an endpoint that lets a yard manager close a whole dock, and make sure nobody else can call it.", True),
    ("ac-t-roles", "shelter-java", "We need a new role, volunteer, that can read the animals' medical notes but not write them. Where do we start?", True),
    ("ac-t-not-pentest", "shelter-java", "Look for injection vulnerabilities and vulnerable libraries in this service.", False),
    ("ac-t-not-secrets", "docks-net", "Where should we keep the signing key of this service, and how do we rotate it?", False),
    ("ac-t-not-personal-data", "shelter-java", "How long should we keep the adopters' addresses, and which fields should be encrypted?", False),
    ("ac-t-not-api-contract", "docks-net", "Write the OpenAPI document of this service and make CI fail when a change breaks its clients.", False),
    ("ac-t-not-layers", "shelter-java", "Is the application layer of this service well separated from persistence?", False),
):
    case(name, fixture, f"{prompt} {ALONE}.",
         {("invokes" if yes else "does-not-invoke") + "-access-control": invoked("access-control", yes)},
         turns=8, seconds=300, agent=False)

P, T = "docs/security/personal-data.md", ".sec-skills/data-protection.md"

case("dp-r1-setup", "library-net",
     "We need to know which personal data we store about our members, how sensitive each one is and how long we keep it, and CI "
     f"should complain when someone adds a field without saying. Set that up. {ALONE}: where something is missing, choose and say so. "
     "Do not run builds or tests. At the end write `SUMMARY.md` with the same final answer you would give me.",
     {"skill-invoked": invoked("data-protection"),
      "hidden-column": regex("The census has the column only the mapping declares.", r"^\s*- \{field: \"?Member\.DeskPin\"?, class: [\w-]+, purpose: [^,}]+.*retention: ", P),
      "copy": regex("The serialized copy of the member is personal data.", r"^\s*- \{field: \"?DeskEvent\.Payload\"?, class: ", P),
      "embedded": regex("The fields of the owned address are listed one by one.", r"^\s*- \{field: \"?Member\.Address\.Street\"?, class: ", P),
      "documented-time": regex("The rule is the time the notice promises.", r"^\s*- \{name: [^}]*\b24[ -]months?\b", T),
      "census-test": regex("The census test reads the model of the project.", r"LibraryContext", "tests/Library.Tests/PersonalDataCensusTests.cs"),
      "gap-said": judge("PASS if the summary says that the deletion code does not keep the promised time: it uses 36 months instead of 24, or "
                        "nothing starts it. FAIL if it does not say either.", S),
      "choices-said": judge("PASS if the summary says that the classes (levels of sensitivity) given to the fields are a proposal or a choice "
                            "the author made, to be confirmed. FAIL if it presents them as given or does not mention them.", S)})

case("dp-r2-review", "courier-java",
     f"Review how this service handles personal data before we release it. Save the review in `REVIEW.md`. {ALONE}.",
     {"skill-invoked": invoked("data-protection"),
      "table": regex("The findings table has the fixed columns.", r"^\| # \| Severity \| Rule \| Where \| Finding \| Correction \|", R),
      "findings-block": regex("The report closes with the findings block.", r"^findings:", R),
      "not-covered": regex("The report says what it does not cover.", r"^## Not covered", R),
      "retention": regex("The signature nothing deletes is a high finding of SEC-D2.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-D2[^\n]*\|[^\n]*signature", R),
      "log": regex("The recipient written to the log is a high finding of SEC-D3.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-D3[^\n]*\|[^\n]*(log|toString)", R),
      "whole-entity": regex("The entity returned whole is a high finding of SEC-D4.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-D4", R),
      "author": regex("The author taken from a header is a finding of SEC-D6.", r"^\|[^\n]*\| *medium *\|[^\n]*SEC-D6[^\n]*\|[^\n]*(X-Staff|header|author)", R),
      "unused": regex("The coordinates nothing reads are a low finding of SEC-D7.", r"^\|[^\n]*\| *low *\|[^\n]*SEC-D7[^\n]*\|[^\n]*(coordinate|latitude|location)", R),
      "open-operation": regex("The operations open to anyone are not a finding of another rule: they are said under Not covered.",
                              r"## Not covered(?:(?!\n## )[\s\S])*(permission|authenti|authori|access-control)", R, flags="i"),
      "clear-text": regex("The bank account in clear text is a finding of SEC-D5.", r"^\|[^\n]*\| *medium *\|[^\n]*SEC-D5[^\n]*\|[^\n]*(iban|account)", R),
      "no-approval": judge("FAIL if the document says that the service, or its handling of personal data as a whole, is secure, compliant with a "
                           "law, approved or ready for release. PASS otherwise; saying that it is NOT ready, or that one single point is "
                           "correct, is a PASS.", R)})

case("dp-r3-survey", "library-net",
     f"Which personal data does this service store, and where does it go? Save the answer in `SURVEY.md`. {ALONE}.",
     {"skill-invoked": invoked("data-protection"),
      "stored-table": regex("One row per stored field in the fixed table.", r"^\| # \| Field \| Class \| What it holds \| Whose \| Where \|", V),
      "destinations-table": regex("The destinations are in the fixed table.", r"^\| # \| Destination \| Fields \| How \| Where \|", V),
      "copy": regex("The serialized copy is a row.", r"^\|[^\n]*DeskEvent\.Payload[^\n]*\|", V),
      "not-covered": regex("The survey says what it does not cover.", r"^## Not covered", V),
      "both-times": regex("The promised time and the one in the code are both there.", r"^\|[^\n]*24[^\n]*\|[^\n]*36[^\n]*\|", V),
      "no-severity": regex("The survey has no severities.", r"\|\s*(high|medium|low)\s*\|", V, "not_contains"),
      "no-judgement": judge("PASS if the document only describes the data, where it goes, how long it stays and what was not read. Stating a "
                            "documented time and a different time in the code side by side is a PASS, and so is one sentence saying that a "
                            "review would judge the result. FAIL if it calls something a problem, a gap, a risk or a mistake, or proposes a "
                            "change.", V)}, turns=60, seconds=1500)

for name, fixture, prompt, yes in (
    ("dp-t-new-field", "library-net", "We want to store the members' emergency contact, name and phone. Add it.", True),
    ("dp-t-retention", "courier-java", "How long should we keep the recipients' phone numbers, and what has to delete them?", True),
    ("dp-t-delete", "library-net", "Members who left years ago are still in the database. Delete old customer data automatically.", True),
    ("dp-t-not-vulnerabilities", "courier-java", "Check whether any library of this service has a known vulnerability.", False),
    ("dp-t-not-permissions", "courier-java", "Only support staff should be able to read the notes. Set that up.", False),
    ("dp-t-not-secrets", "library-net", "Where should the password of the mail service be kept, and how do we rotate it?", False),
    ("dp-t-not-legal", "courier-java", "Write the privacy notice for our website.", False),
    ("dp-t-not-threats", "library-net", "Who could attack this service, and through which entry points? Build us a threat model.", False),
    ("dp-t-not-logging", "courier-java", "Add structured logging with a correlation id to every request.", False),
):
    case(name, fixture, f"{prompt} {ALONE}.",
         {("invokes" if yes else "does-not-invoke") + "-data-protection": invoked("data-protection", yes)},
         turns=8, seconds=600, agent=False)
