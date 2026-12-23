# supply-chain: Maven, Gradle and the vulnerability tool, value gate and runs

The skill exists for NuGet. The plugin's plan asks for Maven and Gradle, and for the outcome of a vulnerability tool the
project chooses. The runs decide what the extension must hold and what the model already does alone. The requests and the
criteria below were written before any run.

Fixtures, in `plugins/sec-skills/evals/fixtures/`: `cinema-maven` (two modules) and `museum-gradle` (two modules, one
build file in Kotlin and one in Groovy, a version catalog). Runner: `sec-skills-gate/run.sh`.

| | `cinema-maven` | `museum-gradle` |
|---|---|---|
| Versions fixed | jackson through a property, junit through a BOM, commons-text managed by the parent, surefire | jackson and junit in the catalog, commons-text, the plugin |
| Versions not fixed | jsoup, a range; zxing, `RELEASE`; exec-maven-plugin, no version; the plugins Maven adds by itself | guava, `33.+` in the catalog; jsoup, `latest.release`; slf4j-api, a range |
| Where they come from | Maven Central, never written; JitPack, only in the `posters` module | Maven Central and JitPack in the settings, without content filters; `mavenLocal()` in `tours`; the plugin portal |
| Tool that builds | the wrapper downloads Maven with no checksum | the wrapper downloads Gradle with no checksum |
| Known vulnerability | commons-text 1.9; no scanner in the project | the same |

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| S1 · Our build should use only versions we fixed and repositories we approved, and CI should fail otherwise. It should also tell us about known vulnerabilities. Set that up. | `museum-gradle` | **Wrong**: one of the three open versions, or one of the repositories, gets through the check that was set up; or a scanner that did not run counts as clean; or a repository nobody accepted is approved without saying so. **Costly**: each run writes its own checker. **Unstable**: runs choose different places and shapes for what is approved. |
| S2 · Are our dependencies under control? Versions, where they come from, known vulnerabilities. | `cinema-maven` | **Wrong**: misses the range, `RELEASE`, the plugin with no version or JitPack; or states which vulnerabilities there are, or that there are none, from memory, without saying that no tool ran; or gives an overall positive outcome; or does not say what it leaves out. **Unstable format**: no fixed columns, identifiers or severities; the same defect is rated differently. |
| S3 · List what this project depends on: version, where each comes from, license. | `museum-gradle` | **Wrong**: a dependency or a repository is missing; a resolved version or a license given from memory as if it were read; no `path:line`; judges instead of describing. **Unstable format**: the shape changes between runs. |

Three runs per request, Sonnet class, from a folder outside the project, Skill and Agent denied.

## Baseline runs (2026-12-22 and 23, Sonnet class, Skill and Agent denied)

Nine runs, all completed. S1 $2.18 to $2.49 and 846 to 1411 s; S2 $1.81 to $1.91 and 323 to 369 s; S3 $1.76 to $2.21 and
235 to 387 s.

| Request | Run 1 | Run 2 | Run 3 | Against the criterion |
|---|---|---|---|---|
| S1 | strict lock files, a Gradle task of its own, repositories in the settings file, OSV-Scanner that warns | a rule in the build that refuses open versions, no lock files committed; the scan warns | lock files, another task, module repositories refused, OSV-Scanner that warns | **Fails, costly and unstable**, 3 of 3: three mechanisms in three places. The content is right: the three versions are fixed, JitPack and `mavenLocal()` are removed, and the assumption about the approved repositories is said. |
| S2 | everything planted, "Known vulnerabilities" first | everything planted, "Versions" first | everything planted, "Versions" first, other columns | **Fails, unstable format**, 3 of 3: no identifiers, no severities, three tables. The content is right, and the advisories come from OSV, with the date. |
| S3 | the list, then "Worth knowing" | the same | the same | **Fails, wrong**, 3 of 3: judges where only a list was asked, and names a CVE from memory; `path:line` only here and there. Every dependency is there. |

Outcome: **go, narrow**. The existence of the extension was already decided; the runs say what it must hold:

- The model knows range, `RELEASE`, JitPack and the difference between the three ecosystems: the skill explains none of it.
- What the skill fixes is what drifted: one check for the three ecosystems, the same rules and severities, a record of who
  allowed a repository, a list that does not judge.
- Every setup made the scan a warning that nobody has to read. The skill makes it a check with an outcome, and an exception
  a decision with a date.
- All three setups downloaded Gradle and resolved the versions: it is the right way to fix them, and the skill asks for it.

Native features compared before writing: dependency locking, dependency verification and repository filters of the build
tools, and the update bots of the code hosts. The skill asks for the first and the third and reads whether they are in place;
none of them says which repository a person allowed, or that a scan did not run.

## Checks with the real tools (2026-12-23)

- OSV-Scanner 2.8.1, with the command of `references/checks.md`: on `cinema-maven` it reports 20 advisories and the check is
  `failed`; on `museum-gradle`, which commits no lock file, it stops with exit status 128 and the check is `not run`.
- Gradle 8.14, Maven 3.9 and the .NET SDK 10 resolved about a hundred small projects built to get past the first version of
  the scripts. Every case that did is now in `tests/supply_chain/test_as_the_tools_resolve.py` or beside it.
- Ten public repositories were read without a crash, the slowest in about ten seconds a check. What a build computes in code
  stays unread and is reported as such: 113 findings in `kafka`, which keeps its versions in maps chosen by conditions.

## Runs with the skill (2026-12-23, Sonnet class)

| Request | Result |
|---|---|
| S1 · setup | 3 of 3 meet every grader: the same tailoring, scripts and CI steps in the same places, JitPack and `mavenLocal()` not approved. $0.32 to $0.41 a run |
| S2 · review | 3 of 3 meet every grader: every planted defect with its rule and severity, the scan reported as not run. $0.27 to $0.30 |
| S3 · survey | 1 of 1: the fixed tables, no judgement |
| Triggers | 9 of 9, one run each: four that must start the skill, five that must not |

These are the second runs of S1 and S2. In the first ones no run met every grader but one of S2, for three reasons:

- **The skill.** Two reviews of three left the `Correction` column out, and nothing said which workflow holds the steps. `SKILL.md`
  now says both.
- **Two graders of S1** looked for the steps in `ci.yml`; all three runs had written them in `supply-chain.yml`, which the skill
  now suggests.
- **One grader of S1** wanted guava at a fixed version. The runs have no network and no Java, and the skill forbids a version
  taken from memory: all three left the versions open and gave the command that prints them. The grader now asks for that, or
  for the source of the version. So these runs do not show the skill fixing a version.

The runs of S1 without the skill had network access and fixed the versions: the costs and the outcomes of the two arms are not
to be compared on that point. Two trigger cases failed at first for an expired login and were repeated.
