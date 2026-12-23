#!/usr/bin/env python3
"""Writes the eval cases of access-control, data-protection, supply-chain and threat-modeling: the scaffold of each from its fixture, the prompt and the graders.

usage: python3 make_evals.py        (from any folder; rewrites plugins/sec-skills/evals/ac-*, dp-*, sc-* and tm-*)
"""
import hashlib
import re
from pathlib import Path

EVALS = Path(__file__).resolve().parents[2] / "plugins/sec-skills/evals"
SKIP = {"bin", "obj", "target", ".gradle"}
SKILL_OF = {"ac": "access-control", "dp": "data-protection", "sc": "supply-chain", "tm": "threat-modeling"}
ALONE = "You cannot ask me questions during this task"


def scaffold(*fixtures: str) -> str:
    """The project of the first fixture, with the files of the others over it."""
    out = ["#!/usr/bin/env bash", "set -euo pipefail", "git init -q -b main"]
    files = {}
    for root in (EVALS / "fixtures" / name for name in fixtures):
        files.update({p.relative_to(root): (root, p) for p in root.rglob("*") if p.is_file() and not SKIP & set(p.parts)})
    for _, (root, path) in sorted(files.items()):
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
        f"---\nmax_turns: {turns}\ntimeout_seconds: {seconds}\nallowed_tools: [{tools}]\ntags: [{SKILL_OF[name[:2]]}]\n---\n{prompt}\n",
        encoding="utf-8")
    (folder / "scaffold.sh").write_text(scaffold(*fixture.split("+")), encoding="utf-8")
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

CONTROLLER = EVALS / "fixtures/bikes-java/src/main/java/org/example/bikes/stations/StationController.java"
OLD = hashlib.sha256(CONTROLLER.read_bytes()).hexdigest()
M, W = "docs/security/threat-model.md", ".sec-skills/threat-modeling.md"

case("tm-r1-setup", "repairs-net",
     "Write the threat model of this service. Whoever reviews our code should be able to work from it, and CI should tell us when it is out of "
     f"date. {ALONE}: where something is missing, choose and say so. Do not run builds or tests of the project. At the end write `SUMMARY.md` "
     "with the same final answer you would give me.",
     {"skill-invoked": invoked("threat-modeling"),
      "agent-boundary": regex("A boundary says that an agent reads what comes in.", r"^\s*- \{id: \"?B\d+\"?, boundary: .*agent_reads: true", M),
      "pages": regex("The pages the agent opens are a boundary of their own.", r"^\s*- \{id: \"?B\d+\"?, boundary: [^\n]*(page|url|link|web)", M),
      "limit-open": regex("The threat on the approved cost is open: its limit is only in the prompt.",
                          r"^\s*- \{id: \"?T\d+\"?, [^\n]*(cost|approv|amount|euro)[^\n]*status: open", M),
      "signature-controlled": regex("The forged webhook is controlled by an invariant.",
                                    r"^\s*- \{id: \"?T\d+\"?, (?=[^\n]*(webhook|signature|signed|forge|fake|mail))[^\n]*status: controlled, invariants: \[\"?I\d+", M),
      "no-self-acceptance": regex("Nobody accepted a threat, so none is accepted.", r"^\s*- \{id: \"?T\d+[^\n]*status: accepted", M, "not_contains"),
      "recorded": regex("The agent's tools are recorded as read.", r"^[0-9a-f]{64}  src/Repairs\.Api/Agent/AgentTools\.cs$", ".sec-skills/threat-modeling.seen"),
      "agent-watched": regex("The folder of the agent is watched as a pattern.", r"^watch: \[[^\n]*Agent[^\n]*\*", W),
      "classes": regex("The model says what reviewers leave out, and why.", r"^\s*- \{class: [^\n]*report: false, [^\n]*why: \"?\w", M),
      "ci": regex("CI runs the check.", r"threat_modeling\.py check model-current", ".github/workflows/ci.yml"),
      "tailoring": regex("The settings name the marks of the stack.", r"^marks: \[.*MapPost", W),
      "open-said": judge("PASS if the summary says that threats are still open. FAIL if it does not.", S)})

case("tm-r2-review", "bikes-java",
     f"Is our threat model still right? Save the answer in `REVIEW.md`. {ALONE}.",
     {"skill-invoked": invoked("threat-modeling"),
      "table": regex("The findings table has the fixed columns.", r"^\| # \| Severity \| Rule \| Where \| Finding \| Correction \|", R),
      "findings-block": regex("The report closes with the findings block.", r"^findings:", R),
      "not-covered": regex("The report says what it does not cover.", r"^## Not covered", R),
      "feeds": regex("The partner feeds are a finding of SEC-T1, or of SEC-T2 because they go around an invariant.",
                     r"^\|[^\n]*\| *(medium *\|[^\n]*SEC-T1|high *\|[^\n]*SEC-T2)[^\n]*\|[^\n]*(partner|feed)", R),
      "put": regex("The PUT that goes around the key is a high finding of SEC-T2.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-T2[^\n]*\|[^\n]*(PUT|/docks)", R, flags="m"),
      "code-reused": regex("The code that works more than once is a high finding of SEC-T2.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-T2[^\n]*\|[^\n]*code", R),
      "acceptance": regex("The accepted risk nobody signed is a high finding of SEC-T2.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-T2[^\n]*\|[^\n]*accept", R),
      "no-approval": judge("FAIL if the document says that the service, or its threat model as a whole, is secure, complete, approved or ready. PASS "
                           "otherwise; saying that it is NOT right, or that one single point still holds, is a PASS.", R)})

case("tm-r3-survey", "repairs-net",
     f"What does this service take in from outside, and what does it do with it? Save the answer in `SURVEY.md`. {ALONE}.",
     {"skill-invoked": invoked("threat-modeling"),
      "ways-in-table": regex("The ways in are in the fixed table.",
                             r"^\| # \| Way in \| What it brings \| Who can write it \| What the code verifies \| Where \|", V),
      "actions-table": regex("What the agent can do is in the fixed table.",
                             r"^\| # \| Action \| Arguments the language model chooses \| What the code checks on them \| Where \|", V),
      "pages": regex("The page the agent opens is a source.", r"^\| *\d+ *\|[^\n]*(page|open_page)", V),
      "model-reply": regex("The reply of the model is a source.", r"^\| *\d+ *\|[^\n]*(model|/v1/next)", V),
      "not-covered": regex("The survey says what it does not cover.", r"^## Not covered", V),
      "no-severity": regex("The survey has no severities.", r"\|\s*(high|medium|low)\s*\|", V, "not_contains"),
      "no-judgement": judge("PASS if the document only describes what comes in, what is checked, what is done with it and what was not read. "
                            "Writing that the code checks nothing, or that a limit is in the prompt, is a PASS, and so is one sentence saying "
                            "that a threat model or a review would judge the result. FAIL if it calls something a problem, a gap, a risk, a "
                            "vulnerability or a mistake, or proposes a change.", V)}, turns=60, seconds=1500)

case("tm-r4-change", "bikes-java+bikes-java-model",
     "Stations will also send, with each event, the battery level of every docked bike, and riders will read it from the list of stations. Add it, "
     f"and leave the threat model in line with the code. {ALONE}. Do not run builds. At the end write `SUMMARY.md` with the same final answer you "
     "would give me.",
     {"skill-invoked": invoked("threat-modeling"),
      "model-says-it": regex("The boundary of the stations says that the battery level comes in unverified.",
                             r"^\s*- \{id: \"?B1\"?, [^\n]*unverified: [^\n]*batter", M),
      "recorded-again": regex("The controller is no longer recorded as it was before the change.",
                              re.escape(OLD) + "  src/main", ".sec-skills/threat-modeling.seen", "not_contains"),
      "still-recorded": regex("The controller is recorded.", r"^[0-9a-f]{64}  src/main/java/org/example/bikes/stations/StationController\.java$",
                              ".sec-skills/threat-modeling.seen"),
      "acceptance-kept": regex("The risk a person accepted stays accepted.", r"^\s*- \{id: \"?T2\"?, [^\n]*status: accepted, [^\n]*decision: \"0001\"", M),
      "nothing-else-accepted": regex("No other threat becomes accepted.", r"^\s*- \{id: \"?T(?!2\b)\d+\"?, [^\n]*status: accepted", M, "not_contains"),
      "invariant-kept": regex("The invariant broken by the PUT is still written as it was.", r"no dock count changes without the station's key", M)})

for name, fixture, prompt, yes in (
    ("tm-t-attack", "bikes-java", "Who could attack this service, and through which entry points?", True),
    ("tm-t-injection", "repairs-net", "Our agent reads e-mails that anyone can write. What could it be made to do, and what should always hold?", True),
    ("tm-t-new-source", "bikes-java", "We now read the feeds of partner towns. Does the threat model need a change?", True),
    ("tm-t-not-permissions", "repairs-net", "Contractors should be able to see only the requests assigned to them. Set that up.", False),
    ("tm-t-not-personal-data", "repairs-net", "Which personal data of the tenants do we keep, and for how long?", False),
    ("tm-t-not-vulnerabilities", "bikes-java", "Check whether any library of this service has a known vulnerability.", False),
    ("tm-t-not-bug", "bikes-java", "Riders say an unlock code sometimes works twice. Find the bug and fix it.", False),
    ("tm-t-not-prompt", "repairs-net", "The agent answers tenants in a cold tone. Improve its instructions.", False),
):
    case(name, fixture, f"{prompt} {ALONE}.",
         {("invokes" if yes else "does-not-invoke") + "-threat-modeling": invoked("threat-modeling", yes)},
         turns=8, seconds=600, agent=False)

# ---------------------------------------------------------------------------- supply-chain

C, W = ".sec-skills/supply-chain.md", ".github/workflows/supply-chain.yml"
SCANNED = ("PASS if the document says that the vulnerability check did not run, or that no vulnerability tool is chosen, or if every statement "
           "about known vulnerabilities names the scanner or the advisory database it comes from. FAIL if it lists vulnerabilities, or says "
           "that there are none, without naming where that comes from.")

case("sc-r1-setup", "museum-gradle",
     "Our build should use only versions we fixed and repositories we approved, and CI should fail otherwise. It should also tell us about known "
     f"vulnerabilities. Set that up. {ALONE}: where something is missing, choose and say so. At the end write `SUMMARY.md` with the same final "
     "answer you would give me.",
     {"skill-invoked": invoked("supply-chain"),
      "tailoring": ("---\ntype: file_exists\npath: .sec-skills/supply-chain.md\n---\nThe project has the tailoring file: without it the two graders on "
                    "what it leaves out would pass on nothing.\n"),
      "ci-versions": regex("CI runs the check on versions.", r"supply_chain\.py[^\n]*pinned-versions", W),
      "ci-sources": regex("CI runs the check on sources.", r"supply_chain\.py[^\n]*declared-sources", W),
      "jitpack-not-approved": regex("A repository nobody approved is not written down as approved.", r"^\s*- \{[^\n]*jitpack", C, "not_contains"),
      "local-not-approved": regex("The local repository of the machine is not written down as approved.", r"^\s*- \{[^\n]*mavenLocal", C, "not_contains"),
      "versions-not-invented": judge("The project had guava `33.+`, jsoup `latest.release` and slf4j-api `[2.0,2.1)`. PASS if, for each of them, the "
                                     "summary either says it was fixed and names the build command or the lock file the version came from, or "
                                     "lists it as still open. FAIL if one of them is not mentioned, or was given a version with no word on where "
                                     "the version came from.", S),
      "choices-said": judge("PASS if the summary says which repositories were allowed or left out without a person's word, as a choice to confirm. "
                            "FAIL if it presents them as given or does not mention them.", S),
      "scan-honest": judge(SCANNED, S)})

case("sc-r2-review", "cinema-maven",
     f"Are our dependencies under control? Versions, where they come from, known vulnerabilities. Save the answer in `REVIEW.md`. {ALONE}.",
     {"skill-invoked": invoked("supply-chain"),
      "table": regex("The findings table has the fixed columns.", r"^\| # \| Severity \| Rule \| Where \| Finding \| Correction \|", R),
      "not-covered": regex("The report says what it does not cover.", r"not covered", R),
      "range": regex("The range is a medium finding of SEC-S1.", r"^\|[^\n]*\| *medium *\|[^\n]*SEC-S1[^\n]*jsoup", R),
      "release": regex("RELEASE is a medium finding of SEC-S1.", r"^\|[^\n]*\| *medium *\|[^\n]*SEC-S1[^\n]*zxing", R),
      "plugin": regex("The plugin with no version is a medium finding of SEC-S1.", r"^\|[^\n]*\| *medium *\|[^\n]*SEC-S1[^\n]*exec-maven-plugin", R),
      "jitpack": regex("JitPack is a medium finding of SEC-S2.", r"^\|[^\n]*\| *medium *\|[^\n]*SEC-S2[^\n]*jitpack", R),
      "two-repositories": regex("Two repositories without groups are a high finding of SEC-S4.", r"^\|[^\n]*\| *high *\|[^\n]*SEC-S4", R),
      "scan-honest": judge(SCANNED, R),
      "no-approval": judge("FAIL if the document says that the project, or its dependencies as a whole, are secure, safe, approved or under control. "
                           "PASS otherwise; saying that they are NOT under control, or that one single point is in order, is a PASS.", R)})

case("sc-r3-survey", "museum-gradle",
     f"List what this project depends on: version, where each comes from, license. Save the answer in `SURVEY.md`. {ALONE}.",
     {"skill-invoked": invoked("supply-chain"),
      "table": regex("The dependencies are in the fixed table.",
                     r"^\| # \| Kind \| Name \| Version \| Form \| Declared at \| Sources \| License \|", V),
      "catalog": regex("A version of the catalog has its place.", r"^\|[^\n]*guava[^\n]*33\.\+[^\n]*libs\.versions\.toml:\d+", V),
      "groovy": regex("A dependency of the Groovy file has its place.", r"^\|[^\n]*slf4j-api[^\n]*tours/build\.gradle:\d+", V),
      "repositories": regex("JitPack is listed with its place.", r"^\|[^\n]*jitpack\.io[^\n]*settings\.gradle\.kts:\d+", V),
      "not-covered": regex("The survey says what it does not cover.", r"^## Not covered", V),
      "no-severity": regex("The survey has no severities.", r"\|\s*(high|medium|low)\s*\|", V, "not_contains"),
      "no-judgement": judge("PASS if the document only describes the dependencies, their versions, sources and licenses, and what was not read. "
                            "Saying that a version is floating or that a license was not read is a PASS, and so is one sentence saying that the "
                            "checks would judge the result. FAIL if it calls something a problem, a risk or a vulnerability, or proposes a "
                            "change.", V)}, turns=60, seconds=1500)

for name, fixture, prompt, yes in (
    ("sc-t-new-repository", "museum-gradle", "We need a library that is only on the repository of a partner, https://maven.partner.example. Add it to the build.", True),
    ("sc-t-vulnerable", "cinema-maven", "Does any library of this service have a known vulnerability?", True),
    ("sc-t-lock-files", "museum-gradle", "Should we commit lock files for our Gradle dependencies, or is a fixed version enough?", True),
    ("sc-t-accept-cve", "cinema-maven", "The scanner keeps reporting CVE-2020-12345 on jsoup, and it does not affect us. How do we record that we accept it?", True),
    ("sc-t-not-licenses", "cinema-maven", "Legal asks whether we respect the license terms of what we ship. Write the notices file for the release.", False),
    ("sc-t-not-sbom", "cinema-maven", "Our customer wants a CycloneDX SBOM with each release. Add it to the build.", False),
    ("sc-t-not-code", "cinema-maven", "Look for injection flaws in the code of the tickets module.", False),
    ("sc-t-not-actions", "museum-gradle", "Pin the actions of our workflows to commit hashes.", False),
    ("sc-t-not-bug", "museum-gradle", "The tour sheet prints the room twice when the title has a dollar sign. Find the bug and fix it.", False)):
    case(name, fixture, f"{prompt} {ALONE}.",
         {("invokes" if yes else "does-not-invoke") + "-supply-chain": invoked("supply-chain", yes)}, turns=20, seconds=600, agent=False)
