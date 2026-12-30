---
name: threat-modeling
description: "Writes and keeps the threat model of a product: where outside data gets in, what could go wrong, which invariants stop it, which risks a person accepted, what reviewers should report. One committed file, which CI flags when code at a way in changes. Covers text an AI agent reads (mail, pages) and its tools. Use for a threat model, trust boundaries, attack surface, prompt injection by design, whether the model still holds, or to list what comes in from outside and where it goes. Not for permissions (access-control), personal data (data-protection), hunting vulnerabilities, or a pentest."
metadata:
  minimum-model: Sonnet class or above
---

# Threat modeling

Needs a model of Sonnet class or above. On a less capable model, tell the person before going on.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the project's root.

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/threat_modeling.py" skill-run    # first call of a run: prints a stamp
python3 "${CLAUDE_SKILL_DIR}/scripts/threat_modeling.py" config       # validate the tailoring
python3 .sec-skills/scripts/threat_modeling.py check <check-id>           # one check, see references/checks.md
python3 .sec-skills/scripts/threat_modeling.py seen --file <path> [<path> ...]   # record files after reading the model against them
python3 "${CLAUDE_SKILL_DIR}/scripts/threat_modeling.py" skill-run --since <stamp> --outcome ok|failed|not_run   # last call
```

Open every run of this skill with `skill-run` and close it with the last line, also when the work stops halfway: `ok`
when you delivered what was asked, findings included, `failed` when you stopped halfway, `not_run` when you could not
start. It records the run where `HARNESS_TRACE_DIR` points (names, times and outcome only). When the first call says
there is no trace folder, skip the last one.

Which section applies: "what comes in from outside, and where does it go" is a survey (5); "is the model still right",
or a review of code against it, is a review (4); writing the model, or changing it with the code, is 2; running the
checks, or reading one that failed, is 3; accepting a risk is also a decision (6).

## 1. Tailoring

Read `.sec-skills/threat-modeling.md`, or the path the project's `AGENTS.md` or `CLAUDE.md` gives: then pass it with
`--tailoring` to `config`, `check` and `seen`, in CI too. The values are the keys of its YAML front matter; keep the
keys you do not know. If the file is missing, a survey and a review go on without it, and the review offers it at the
end; section 2 proposes it from [assets/threat-modeling.md](assets/threat-modeling.md) with what the code shows, and
asks the person, in one message with a recommendation for each, only for what it does not show. The file is committed
with the project. When nobody can answer, go on with the recommendation, write it under "To confirm" in the file and
list it in your reply. Then run `config`: it fails on a value the checks cannot use, and lists what nobody chose yet.
Whether the files and folders exist, the checks say.

The tailoring chooses variants; it never waives a rule. In a repository with several services, each has its own
tailoring and model. Run from the repository's root with `--tailoring services/<name>/.sec-skills/threat-modeling.md`,
and write every path from that root, so that code the services share can be named.

## 2. Write or change the model

Read [references/rules.md](references/rules.md) and [references/checks.md](references/checks.md), which gives the format
of the entries. The request is for the files: write them. Fix the code only when asked.

**The first model.**

1. Read the code from every way in to its effects. Include what the service fetches, what a language model answers and,
   for an agent, every text it opens on its own.
2. Write the model from [assets/threat-model.md](assets/threat-model.md), at the path `model` names, with its headings.
   When the project already has a threat model, propose moving its content into this form, in the same file, and do it
   once the person agrees. When nobody can answer, leave that file as it is, write the new one beside it and say so. A
   risk it accepted without an accepted decision becomes an open threat, with the decision proposed (6).
3. One boundary per way in. Say what is verified and what that proves, then what still comes in unverified.
4. Threats: who does what, with which harm. Keep every one that could happen to this product and that somebody would act
   on, and leave out the generic ones: they bury the others. Every boundary has at least one.
5. Set a threat to `controlled` only after opening the code that enforces its invariant and the test that would fail
   without it. Otherwise it is `open`, also when the control is written in a prompt or a document, or when only its test
   is missing: then name the code in `enforced_by` and leave `tested_by` `null`. Set `accepted` only when the decision
   it names is already accepted by a person: otherwise propose the decision (6) and leave the threat open.
6. `finding_classes`: what a reviewer of this product should report, and what to leave out, with the fact that makes it
   pointless here. Leave out nothing a threat or a rule of a catalog covers.
7. For an agent, name in `watch` the folder of its prompts and tools and, for one that runs in CI, its workflows, as
   patterns: a new tool is a new thing outside text can reach.
8. If `.sec-skills/scripts/sec_common.py` exists with another `SCRIPT_VERSION` than this skill's, propose updating the
   scripts of every sec-skills skill the project uses, and copy nothing until the person agrees: they share that folder,
   and scripts of different releases stop. Otherwise copy the `.py` files of [scripts/](scripts/) into
   `.sec-skills/scripts/`.
9. Run `check model-current`: it lists the files the model depends on. Read those you have not read, correct the model,
   then `seen --all` and both checks again. In a scratch copy, add a file with a way in and see `model-current` fail.
10. Propose one CI step per check, on every pull request and on the integration branch, through the project's own CI
    conventions or skill when it has one; add them when the request asks for CI. Open threats do not fail them: every
    report names them first.
11. Tell reviewers where the model is: propose one line in the project's `AGENTS.md` or `CLAUDE.md`, such as "Before
    reviewing code, read `docs/security/threat-model.md`". Without such a file, give the line in the reply. Propose
    required owners for the model, the tailoring, the scripts and the decisions: who changes them changes the check.

The model lists weaknesses nobody has fixed. Before it is committed, say who can read the repository, or that you cannot
tell. When outsiders can, propose to keep the detail of open threats in the project's private tracker, and here only
their title and its reference.

**A change.** Read what changed, correct every entry it touches, its threats and its invariants, then record with `seen
--file` only the files you read, and run both checks. After a merge or a rebase with a conflict in the `.seen` file,
read the files in conflict and run it on them. A change that breaks an invariant is a finding to report, not a reason to
reword the invariant.

## 3. Checks

Run each check of [references/checks.md](references/checks.md) with its own command, from this skill's folder with
`--root <project>` when the project has no copy of the scripts. Report the outcome in the words the script prints:
`failed`, `no findings on the rules verified` or `not run: <reason>`. Never write "passed" or that the product is safe:
the checks measure only their own rules.

A finding of `model-current` is cleared by reading the file and correcting the model, never by recording the file alone.

## 4. Review

1. Run both checks from this skill's folder with `--root <project>`: they only read. Keep every output: without a
   tailoring they print `not run` and the reason.
2. Hand the review to the `security-design-reviewer` agent with: skill `threat-modeling`, the commit (`git rev-parse
   --short HEAD`, with "uncommitted changes" when `git status --porcelain` prints any), today's date, the language of
   the person's request, the scope, the paths of the tailoring and of the threat model, in whatever form it is, the
   decisions folder, the outputs of step 1 and the absolute path of this skill's folder. For a branch, add `git diff
   <base>...HEAD`: the agent cannot run git, and needs it to tell what the branch itself adds to the model. Do not add
   your own assessment: the review is worth having because it is independent.
3. Give the person the agent's report as it is, in the reply, headings and closing block included. After it, offer to
   correct the model (2).
4. If the agent cannot start or stops halfway, start it once more. If it fails again, read
   [../../agents/security-design-reviewer.md](../../agents/security-design-reviewer.md) and carry out the review
   yourself, with its steps and its report in the same shape, and say under "Not covered" that the review was not
   independent.

## 5. Survey

Read every way in and follow it to its effects, then fill [assets/survey.md](assets/survey.md), with its headings,
columns and order, and give it in the reply, or in the file the person asked for. Drop the table on agents when there is
none.

A survey describes: add no threats, findings, severities, advice, or order of what to fix, and nothing that calls a fact
missing, weak or dangerous. What the code does not verify is written as "nothing", without comment. In one closing
sentence, say that a threat model or a review is what judges it.

## 6. Decisions

Accepting a threat, leaving out a class of findings that a document, an issue or the person has raised (name the
decision in its `why`), and every exception are decisions. Offer to record each as proposed in the decision register of
an installed plugin that keeps one (for example with an ADR skill); without one, propose a file in `decisions_dir` with
the fields that [references/checks.md](references/checks.md) lists, with `status: proposed`. A person accepts it, never
this skill. Once they have said so, record it: the decision's status first, with who accepted in `deciders`, then the
threat as `accepted` with the decision's `id`.
