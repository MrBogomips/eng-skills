# Supply chain rule catalog

Contents: SEC-S1 fixed versions · SEC-S2 declared sources · SEC-S3 decision for an added source · SEC-S4 who serves
what · SEC-S5 build tool · SEC-S6 reported vulnerabilities.

Rules of the `supply-chain` skill, prefix `SEC-S`. Each rule has a stable identifier and a fixed severity: a review
or a check cites them and never changes the severity. The tailoring file chooses a rule's variant; it never waives a
rule. An exception is a decision accepted by a person in the project's decision register, listed under `exceptions`
([checks.md](checks.md) says how).

Severity: **high** lets a third party change the code that runs without any change in the repository; **medium**
lets the code that runs change, or a known weakness stay in it, without a person deciding it; **low** leaves a build
input to the machine that runs it.

This version covers NuGet, Maven and Gradle.

On a pull request a check runs only when a file it reads, or that the vulnerability tool may read, changed; every check
runs in full on a schedule and on the integration branch.

## SEC-S1 · medium

Every direct dependency resolves to one version fixed in the repository.

- **Applies to:**
  - NuGet: `PackageReference`, `GlobalPackageReference`, `PackageVersion` under central package management,
    `PackageDownload`, `packages.config`, MSBuild SDKs and local tools, in project files of any kind.
  - Maven: dependencies, imported BOMs, an external parent, plugins with their own dependencies, build extensions,
    annotation processors, files the dependency plugin copies, profiles included.
  - Gradle: every `dependencies` and `constraints` block, forced versions, plugins, the build script's own packages and
    the version catalogs, entries no build file uses included: code of the build can use them. An open version in any
    other string of a build file counts too, such as `'org.example:a:1.+'` given to a method the check does not know.
- **Does not apply to:** transitive dependencies, except with the `lock-file` variant; the build tool (SEC-S5); modules
  that the same build makes (one that only a profile builds is none, for a `-SNAPSHOT`); a dependency without a version
  that a BOM, a platform or a parent manages: the version of that BOM, platform or parent is what must be fixed.
- **What counts as not fixed:** a range, `1.+`, `1.*`, `latest.release`, `RELEASE`, `LATEST`, a `-SNAPSHOT` or changing
  module, a Maven plugin with no version, a property with no value in the project. When a name can have several values,
  each one counts, and so does each value a condition chooses between. In Gradle, a declaration the check cannot read,
  because code builds it, or a build file or a Maven module the project does not hold, is a finding too: nobody can say
  that it is fixed.
- **Variants** (tailoring key `pinning`, one for the project or one for each ecosystem, as in `{nuget: bracketed}`):
  - `exact-version` (default): one version, `1.2.3` or `[1.2.3]`. NuGet restores the lowest version that satisfies the
    reference, so a bare one holds as long as the source still has it. Maven takes a bare version as it is. Gradle can
    raise one only when another package of the same build asks for more, which does not change from one day to the next.
  - `bracketed` (NuGet; elsewhere the same as `exact-version`): only `[1.2.3]`. If a bare version disappears from the
    source, NuGet moves up without any change in the repository.
  - `lock-file` (NuGet and Gradle; Maven has none, and keeps `exact-version`): the committed lock file names every
    direct dependency with its version, and the build uses it: `RestorePackagesWithLockFile` and `RestoreLockedMode` in
    NuGet, `lockAllConfigurations()` in Gradle. It fixes transitive dependencies too, so a declaration may float. A
    snapshot may not: its content changes under the version the file names. Gradle's plugins and the packages of its
    build scripts are not in that file, and still need one version.
- **Verified by:** check `pinned-versions`.

## SEC-S2 · medium

Packages are restored only from sources declared in the tailoring.

- **Applies to:**
  - NuGet: `nuget.config`; `RestoreSources`, `RestoreAdditionalProjectSources` and `RestoreConfigFile` in project files
    and the MSBuild files they import.
  - Maven: `repositories` and `pluginRepositories` of every `pom.xml`, of the POMs with another name that a module, a
    parent, `.mvn/maven.config` or a command names, and of every profile, the settings files the project commits, and
    Maven Central, which Maven always asks.
  - Gradle: every repository except those that publish; also the source repositories of `sourceControl`, and the Gradle
    Plugin Portal when no block replaces it.
  - The address a wrapper downloads Maven, Gradle or its own jar from, when it is not the official one.
  - Options and files that add a source, or build a POM the project does not hold, on command lines: in scripts, any
    YAML file (CI workflows included), MSBuild response files, Dockerfiles, Makefiles, `Jenkinsfile` and `justfile`. A
    POM whose path holds a variable, or that a Dockerfile names and the project does not hold there, is not followed:
    "Coverage" names the command. A command is split as its shell splits it: an option after quotes nested inside the
    same kind of quotes, or after a quoted path that ends in `\`, can be missed. A word that is the name of a tool
    counts as the tool: `docker build -t acme/mvn -f Dockerfile .` is a finding.
- **What counts:** a source of the machine that builds is never a declared one. NuGet: the root `nuget.config` starts
  its `<packageSources>` with `<clear />`, or the user's and the machine's sources apply too. Gradle: no `mavenLocal()`.
  `.mvn/maven.config` names no settings file from outside the project. A build script fetched from the network counts as
  an undeclared source, and so does code in `buildSrc` or `build-logic` that adds repositories, because the check does
  not follow it.
- **Not seen:** a Gradle command that builds another project or build file (`-p`, `-b`, `--include-build`), an option
  with an empty value, a repository added through a variable that holds the list of repositories, and one added inside
  `.let` or `.also` on the repositories the build publishes to. Properties that multiply one another can hold a check
  for minutes: run it with a time limit on a project you do not trust.
- **Does not apply to:** the offline folders the .NET SDK adds by itself; credentials for a source, which belong to the
  project's secrets; the `settings.xml` and init scripts of the machine, which the repository cannot switch off; the
  repositories that the POM of a package adds for its own dependencies, which Maven ignores with `-itr`.
- **Variants:** none.
- **Verified by:** check `declared-sources`.

## SEC-S3 · medium

A source added after setup cites the decision that accepted it.

- **Applies to:** entries of `sources` in the tailoring whose `origin` is not `setup`.
- **Does not apply to:** sources a person allowed when the tailoring was created (`origin: setup`).
- **What counts:** the decision exists in `decisions_dir`, its status is accepted, its `realizes` lists `SEC-S3` and its
  `until`, when it has one, is not in the past.
- **Variants:** none.
- **Verified by:** check `declared-sources`. For the person who reviews the change: an entry that a pull
  request adds with `origin: setup` is a source added after setup.

## SEC-S4 · high

With more than one source, the build says which packages each source may serve.

- **Applies to:** every project, module or plugin set whose effective sources are two or more.
- **Does not apply to:** a build with a single source, such as one mirror in front of the others.
- **What counts:**
  - NuGet: every effective source has an entry in `<packageSourceMapping>`, and no two share a pattern.
  - Gradle: a repository is reserved with `exclusiveContent`, or `content` lists the groups it serves; excluding some
    says nothing of the others. The last one asked may serve the rest.
  - Maven: `.mvn/maven.config` has `-Daether.remoteRepositoryFilter.groupId=true` and
    `-Daether.remoteRepositoryFilter.groupId.basedir=${session.rootDirectory}/.mvn/rrf`, and that folder a file
    `groupId-<repository id>.txt`, one group a line, for every repository but the last one asked. It needs Maven 3.9.
    One repository manager in front of the others is the simpler way.
- **What stays open:** the last repository is still asked for a package the others were expected to have and do not. For
  the groups of internal packages use `exclusiveContent` in Gradle, or a filter that leaves them out of the last one.
- **Variants:** none.
- **Verified by:** check `declared-sources`.
- **Why high:** without it a source can serve a package it should not, so a package published on a public source under
  an internal package's name can replace it.

## SEC-S5 · low

The build tool is fixed in the repository, as the tailoring records.

- **Applies to:** the .NET SDK: version and `rollForward` in the root `global.json`. Maven and Gradle: the wrapper, with
  its scripts, one release in `distributionUrl` and its checksum in `distributionSha256Sum`. Each
  separate build of the repository has a wrapper, in its folder or above.
- **Does not apply to:** the JDK and the .NET runtime of the machine that builds or runs the application; container base
  images.
- **Variants** (tailoring key `sdk_roll_forward`, .NET only): any `rollForward` value of `global.json` (`patch`,
  `feature`, `minor`, `major`, `latestPatch`, `latestFeature`, `latestMinor`, `latestMajor`, `disable`). Without
  `rollForward`, `global.json` means `patch`.
- **Verified by:** check `toolchain`. That CI calls the wrapper, and not an installed `mvn` or `gradle`, is for the
  person who reviews it.

## SEC-S6 · medium

What the project's vulnerability tool reports is fixed, or accepted by a person.

- **Applies to:** every result in the report of the tool that `vulnerability_command` runs.
- **Does not apply to:** a project that has chosen no tool: the check is then `not run`, and says so.
- **What counts:** each advisory is a finding, with the identifier, the level and the score the tool gives it. The
  severity of the rule says only that nobody decided about it: how serious an advisory is, is for the tool and the
  person who reads it. Which advisories count (all of them, or from a level up) is an option of the tool, written in the
  command where a reviewer sees it. A file the tool reads to ignore advisories hides them with no decision:
  `exceptions` is the place for them. The check names under "Coverage" the ones it knows (`.trivyignore`,
  `.trivyignore.yaml`, `osv-scanner.toml`, `.grype.yaml`, `.snyk`); look in the command for any other.
- **Variants:** the tool, chosen by the project.
- **Verified by:** check `known-vulnerabilities`, run on a schedule because new advisories appear without any change in
  the repository, and on a pull request that changes a file the tool may read.
