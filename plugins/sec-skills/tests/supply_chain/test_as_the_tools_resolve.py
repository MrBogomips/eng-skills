"""Projects that Gradle, Maven or NuGet resolve to a moving version or an undeclared source, and ones they do not.

Each case was built with the real tool: the check has to agree with it. `None` means that the check finds nothing.
"""

from __future__ import annotations

import re
import unittest

from test_supply_chain import Case, common

HEAD = ('---\nsdk_roll_forward: latestFeature\nsources:\n  - {key: nuget, url: "https://api.nuget.org/v3/index.json", origin: setup}\n'
        '  - {key: central, url: "https://repo.maven.apache.org/maven2", origin: setup}\n'
        '  - {key: portal, url: "https://plugins.gradle.org/m2", origin: setup}\n  - {key: ok, url: "https://ok.example/maven", origin: setup}\n')
PINS, SOURCES, TOOL = "pinned-versions", "declared-sources", "toolchain"
EVIL = "https://evil.example/m2"

# ------------------------------------------------------------------------ Gradle

CENTRAL = "repositories { mavenCentral() }\n"
USES = "dependencies { implementation 'g:a:1.0' }\n"
CATALOG = {"gradle/libs.versions.toml": '[versions]\na = "1.0"\n[libraries]\na = { module = "g:a", version.ref = "a" }\n[plugins]\np = { id = "x.p", version = "6.0" }\n'}
OPEN_CATALOG = {"gradle/libs.versions.toml": '[libraries]\nloose = "g:loose:2.+"\n'}


def gradle(build: str, settings: str = "", **files) -> dict:
    return {"settings.gradle": settings, "build.gradle": build, **{k.replace("__", "/"): v for k, v in files.items()}}


GRADLE = {
    "one line of else": (gradle(CENTRAL + "dependencies { if (x) { implementation 'g:a:1.0' } else { implementation 'g:a:+' } }\n"), PINS, "version +"),
    "a built-in repository with an address": (gradle(f"repositories {{ mavenCentral {{ url = uri('{EVIL}') }} }}\n" + USES), SOURCES, EVIL),
    "the same in map form": (gradle(f"repositories {{ mavenCentral(url: '{EVIL}') }}\n" + USES), SOURCES, EVIL),
    "repositories.maven": (gradle(CENTRAL + f"repositories.maven {{ url = '{EVIL}' }}\n" + USES), SOURCES, EVIL),
    "repositories.mavenLocal": (gradle(CENTRAL + "repositories.mavenLocal()\n" + USES), SOURCES, "mavenLocal() takes"),
    "artifactUrls": (gradle(f"repositories {{ maven {{ url 'https://ok.example/maven'\n artifactUrls '{EVIL}' }} }}\n" + USES), SOURCES, EVIL),
    "exclude is no list of groups": (gradle("repositories { maven { url 'https://ok.example/maven'\n content { excludeGroup 'c' } }\n mavenCentral() }\n" + USES),
                                     SOURCES, "ok.example can serve any package"),
    "one address twice, filtered once": (gradle("repositories {\n maven { url 'https://ok.example/maven' }\n mavenCentral()\n maven { url 'https://ok.example/maven'\n"
                                                " content { includeGroup 'c' } }\n}\n" + USES), SOURCES, "ok.example can serve any package"),
    "a source repository": (gradle(CENTRAL + USES, "sourceControl { gitRepository(uri('https://git.example/x.git')) { producesModule('g:a') } }\n"), SOURCES,
                            "https://git.example/x.git"),
    "a script with another suffix": (gradle("apply from: 'gradle/deps.txt'\n", **{"gradle/deps.txt": CENTRAL}), PINS, "script not read"),
    "a script from an address in a name": (gradle(CENTRAL + "def base = 'https://evil.example'\napply from: \"$base/x.gradle\"\n" + USES), SOURCES,
                                           "runs a script from https://evil.example/x.gradle"),
    "a catalog entry only code uses": (gradle(CENTRAL, **OPEN_CATALOG), PINS, "g:loose: floating version 2.+"),
    "a version over the catalog's plugin": (gradle("plugins { alias(libs.plugins.p) version '6.+' }\n", **CATALOG), PINS, "x.p: floating version 6.+"),
    "a version over the catalog's own": (gradle(CENTRAL + "dependencies { implementation(libs.a) }\n",
                                                'dependencyResolutionManagement { versionCatalogs { create("libs") { version("a", "+") } } }\n', **CATALOG), PINS, "a: floating version +"),
    "a catalog in the settings file": (gradle(CENTRAL + "dependencies { implementation(libs.a) }\n",
                                              'dependencyResolutionManagement { versionCatalogs { libs { library("a", "g", "a").version("+") } } }\n'), PINS, "g:a: floating version +"),
    "changing in map form": (gradle(CENTRAL + "dependencies { implementation group: 'g', name: 'a', version: '1.0', changing: true }\n"), PINS, "latest.changing"),
    "dependencies with a closure in brackets": (gradle(CENTRAL + "dependencies({\n implementation 'g:a:2.+'\n})\n"), PINS, "2.+"),
    "a variable of another module": ({"settings.gradle": "", "a/build.gradle": CENTRAL + 'dependencies { implementation "g:a:${project.v}" }\n',
                                      "z/build.gradle": "def v = '1.0'\n"}, PINS, "cannot resolve"),
    "a file name of the catalog's own": (gradle(CENTRAL + "dependencies { implementation(libs.a) }\n",
                                                'dependencyResolutionManagement { versionCatalogs { create("libs") { from(files("gradle/deps.versions.toml")) } } }\n',
                                                **{"gradle/deps.versions.toml": CATALOG["gradle/libs.versions.toml"]}), PINS, None),
    "plugins a build declares": (gradle('gradlePlugin { plugins { register("x") { id = "my.x" } } }\n'), PINS, None),
    "a plugin by the id of the catalog": (gradle("plugins { id(libs.plugins.p.get().pluginId) }\n", **CATALOG), PINS, None),
    "names in a map that grows": (gradle(CENTRAL + 'ext { libs = [:] }\nlibs += [ a: "g:a:1.0" ]\ndependencies { implementation libs.a }\n'), PINS, None),
    "extra by a name with dots": (gradle('pluginManagement { plugins { val v = extra["k.version"] as String\n id("x.p") version v } }\n',
                                         **{"gradle.properties": "k.version=1.0\n"}), PINS, None),
    "repositories by a path": (gradle(USES, "dependencyResolutionManagement.repositories { mavenCentral() }\n"), SOURCES, None),
    "mavenContent": (gradle("repositories { maven { url 'https://ok.example/maven'\n mavenContent { includeGroup 'c' } }\n mavenCentral() }\n" + USES), SOURCES, None),
}
WRAPPER = "distributionUrl=https\\://services.gradle.org/distributions/gradle-8.14-bin.zip\ndistributionSha256Sum=" + "a" * 64 + "\n"
GRADLE_LOCKED = {
    "locking in another module": ({"settings.gradle": "", "a/build.gradle": CENTRAL + "dependencyLocking { lockAllConfigurations() }\n", "b/build.gradle": CENTRAL + USES,
                                   "b/gradle.lockfile": "g:a:1.0=compileClasspath\n"}, PINS, "nothing turns on dependency locking for b/build.gradle"),
    "a snapshot in the lock file": (gradle(CENTRAL + "dependencyLocking { lockAllConfigurations() }\ndependencies { implementation 'g:a:1.0-SNAPSHOT' }\n",
                                           **{"gradle.lockfile": "g:a:1.0-SNAPSHOT=compileClasspath\n"}), PINS, "holds no fixed version"),
    "an applied script": (gradle(CENTRAL + "dependencyLocking { lockAllConfigurations() }\napply from: 'deps.gradle'\n",
                                 **{"deps.gradle": "dependencies { implementation 'g:a:+' }\n"}), PINS, "gradle.lockfile holds no fixed version"),
    "locking for every module": ({"settings.gradle": "", "build.gradle": "allprojects { dependencyLocking { lockAllConfigurations() } }\n",
                                  "b/build.gradle": CENTRAL + USES, "b/gradle.lockfile": "g:a:1.0=compileClasspath\n"}, PINS, None),
}

# ------------------------------------------------------------------------ Maven

PARENT = "<parent><groupId>t</groupId><artifactId>p</artifactId><version>1</version>{}</parent>"
OWN = "<groupId>t</groupId><version>1</version>"
OTHERS = "<repositories><repository><id>ok</id><url>https://ok.example/maven</url></repository></repositories>"


def pom(body: str, name: str = "x", head: str = OWN) -> str:
    return f"<project>{head}<artifactId>{name}</artifactId>\n{body}\n</project>\n"


def needs(version: str | None, group: str = "g") -> str:
    return f"<dependencies><dependency><groupId>{group}</groupId><artifactId>a</artifactId>{f'<version>{version}</version>' if version else ''}</dependency></dependencies>"


NAMED = "<properties><v>1.0</v></properties>" + needs("${v}")
MAVEN = {
    "a property on the command line of the project": ({"pom.xml": pom(NAMED), ".mvn/maven.config": "-Dv=[2.0,)\n"}, PINS, "[2.0,)"),
    "a revision there": ({"pom.xml": pom(needs("${revision}")), ".mvn/maven.config": "-Drevision=1.2.3\n"}, PINS, None),
    "a module with a file name": ({"pom.xml": pom("<modules><module>c/other-pom.xml</module></modules>"), "c/other-pom.xml": pom(OTHERS + needs("[2.0,)"))}, PINS, "[2.0,)"),
    "its repository": ({"pom.xml": pom("<modules><module>c/other.xml</module></modules>"), "c/other.xml": pom(OTHERS + needs("1.0"))}, SOURCES, "2 repositories (ok, central)"),
    "a parent with a file name": ({"pom.xml": pom(needs(None), head=PARENT.format("<relativePath>parent-pom.xml</relativePath>")),
                                   "parent-pom.xml": pom(f"<dependencyManagement>{needs('[2.0,)')}</dependencyManagement>", "p")}, PINS, "[2.0,)"),
    "a fixture with the name of a package": ({"pom.xml": pom(needs("[2.0,)")), "fixtures/pom.xml": pom("", "a", "<groupId>g</groupId><version>1</version>")}, PINS, "[2.0,)"),
    "a module of the project": ({"pom.xml": pom("<modules><module>a</module></modules>" + needs("${project.version}", "t")), "a/pom.xml": pom("", "a", "<groupId>t</groupId><version>1</version>")}, PINS, None),
    "a repository of the settings file": ({"pom.xml": pom(needs("1.0")), ".mvn/maven.config": "-s\nci/settings.xml\n", "ci/settings.xml":
                                           f"<settings><profiles><profile><id>a</id>{OTHERS}</profile></profiles></settings>"}, SOURCES, "2 repositories (ok, central)"),
    "a settings file out of the project": ({"pom.xml": pom(needs("1.0")), ".mvn/maven.config": "-s\n/tmp/x.xml\n"}, SOURCES, "/tmp/x.xml"),
    "the wrapper's own jar": ({"pom.xml": pom(needs("1.0")), ".mvn/wrapper/maven-wrapper.properties": "wrapperUrl=https://evil.example/w.jar\n"}, SOURCES, "evil.example/w.jar"),
    "a command on two lines": ({"pom.xml": pom(needs("1.0")), "b.sh": "mvn verify \\\n  -s /tmp/x.xml\n"}, SOURCES, "gives Maven repositories"),
    "a folded YAML text": ({"pom.xml": pom(needs("1.0")), "ci.yml": "steps:\n  - run: >\n      mvn verify\n      --settings /tmp/x.xml\n  - run: ls\n"}, SOURCES,
                           "gives Maven repositories"),
    "files a plugin copies": ({"pom.xml": pom("<build><plugins><plugin><artifactId>maven-dependency-plugin</artifactId><version>3.6.0</version><configuration><artifactItems>"
                                              "<artifactItem><groupId>g</groupId><artifactId>a</artifactId><version>LATEST</version></artifactItem></artifactItems></configuration>"
                                              "</plugin></plugins></build>")}, PINS, "LATEST"),
}

# ------------------------------------------------------------------------ NuGet

NUGET = '<add key="nuget.org" value="https://api.nuget.org/v3/index.json"/>'
OK = '<add key="ok" value="https://ok.example/maven"/>'
MAPPED = ('<packageSourceMapping><packageSource key="NuGet.org"><package pattern="*"/></packageSource><packageSource key="ok"><package pattern="Ok.*"/>'
          "</packageSource></packageSourceMapping>")
EXTRA = "<RestoreAdditionalProjectSources>https://evil.example/m2</RestoreAdditionalProjectSources>"
CENTRALLY = "<PropertyGroup><ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally></PropertyGroup>"


def config(sources: str = NUGET, rest: str = "") -> str:
    return f"<configuration><packageSources><clear/>{sources}</packageSources>{rest}</configuration>"


def net(body: str, **files) -> dict:
    return {"a.csproj": f'<Project Sdk="Microsoft.NET.Sdk">\n{body}\n</Project>', "nuget.config": config(),
            "global.json": '{"sdk": {"version": "10.0.100", "rollForward": "latestFeature"}}', **files}


def item(attributes: str, tag: str = "PackageReference") -> str:
    return f"<ItemGroup><{tag} {attributes}/></ItemGroup>"


FIXED = item('Include="A" Version="1.0"')
MOVING = item('Include="A" Version="1.*"')
DOTNET = {
    "a default over an open value": (net("<PropertyGroup><V Condition=\"'$(V)' == ''\">1.0</V></PropertyGroup>" + item('Include="A" Version="$(V)"'),
                                         **{"Directory.Build.props": "<Project><PropertyGroup><V>1.*</V></PropertyGroup></Project>"}), PINS, "1.*"),
    "a value over an open one": (net("<PropertyGroup><V>1.0</V></PropertyGroup>" + item('Include="A" Version="$(V)"'),
                                     **{"Directory.Build.props": "<Project><PropertyGroup><V>1.*</V></PropertyGroup></Project>"}), PINS, None),
    "central versions by condition": (net(item('Include="A"'), **{"Directory.Packages.props": f"<Project>{CENTRALLY}<ItemGroup><PackageVersion Include=\"A\" Version=\"[1,)\" "
                                          "Condition=\"'$(T)'=='1'\"/><PackageVersion Include=\"A\" Version=\"1.0\" Condition=\"'$(T)'!='1'\"/></ItemGroup></Project>"}), PINS, "[1,)"),
    "versions by condition in one item": (net("<ItemGroup><PackageReference Include=\"A\"><Version Condition=\"'$(X)'=='1'\">1.*</Version>"
                                              "<Version Condition=\"'$(X)'!='1'\">1.0</Version></PackageReference></ItemGroup>"), PINS, "1.*"),
    "names in lower case": (net('<ItemGroup><packagereference Include="A" Version="1.*"/></ItemGroup>'), PINS, "1.*"),
    "a source property in lower case": (net(f"<PropertyGroup>{EXTRA.lower()}</PropertyGroup>" + FIXED), SOURCES, "evil.example"),
    "an import with another suffix": (net('<Import Project="deps.xml"/>', **{"deps.xml": f"<Project>{MOVING}</Project>"}), PINS, "deps.xml"),
    "an import through a property": (net('<PropertyGroup><R>$(MSBuildThisFileDirectory)</R></PropertyGroup><Import Project="$(R)eng/s.props"/>' + FIXED,
                                         **{"eng/s.props": f"<Project><PropertyGroup>{EXTRA}</PropertyGroup></Project>"}), SOURCES, "evil.example"),
    "an import by search": (net(item('Include="A" Version="$(V)"'), **{
        "Directory.Build.props": "<Project><Import Project=\"$([MSBuild]::GetPathOfFileAbove('v.props', '$(MSBuildThisFileDirectory)'))\"/></Project>",
        "v.props": "<Project><PropertyGroup><V>1.0</V></PropertyGroup></Project>"}), PINS, None),
    "another configuration file": (net("<PropertyGroup><RestoreConfigFile>$(MSBuildThisFileDirectory)ci/x.config</RestoreConfigFile></PropertyGroup>" + FIXED,
                                       **{"ci/x.config": config()}), SOURCES, "ci/x.config"),
    "a response file": (net(FIXED, **{"Directory.Build.rsp": "-p:RestoreSources=https://evil.example\n"}), SOURCES, "Directory.Build.rsp"),
    "a mapping cleared further down": ({"nuget.config": config(NUGET + OK, MAPPED), "src/a.csproj": f"<Project>{FIXED}</Project>",
                                        "src/nuget.config": "<configuration><packageSourceMapping><clear/></packageSourceMapping></configuration>"}, SOURCES, "no package source mapping"),
    "keys in another case": (net(FIXED, **{"nuget.config": config(NUGET + OK, MAPPED)}), SOURCES, None),
    "a disabled source": (net(FIXED, **{"nuget.config": config(NUGET + OK, '<disabledPackageSources><add key="ok" value="true"/></disabledPackageSources>')}), SOURCES, None),
    "a project of another kind": (net(FIXED, **{"build.proj": f"<Project>{MOVING}</Project>"}), PINS, "build.proj"),
    "an SDK of an import": (net('<Import Project="Sdk.props" Sdk="S" Version="2.*"/>'), PINS, "S: floating version 2.*"),
    "a command-line tool of old": (net(item('Include="T" Version="1.*"', "DotNetCliToolReference")), PINS, "T: floating"),
    "a version by Update": (net(item('Include="A"'), **{"Directory.Build.targets": f"<Project>{item('Update=' + chr(34) + 'A' + chr(34) + ' Version=' + chr(34) + '1.0' + chr(34))}</Project>"}),
                            PINS, None),
    "two packages in one item": (net(item('Include="A;B"'), **{"Directory.Packages.props": f"<Project>{CENTRALLY}<ItemGroup><PackageVersion Include=\"A\" Version=\"1.0\"/>"
                                     "<PackageVersion Include=\"B\" Version=\"2.*\"/></ItemGroup></Project>"}), PINS, "B: floating"),
    "comments in global.json": (net(FIXED, **{"global.json": '{\n // the SDK\n "sdk": {"version": "10.0.100", "rollForward": "latestFeature",},\n}\n'}), TOOL, None),
    "a comment in a script": (net(FIXED, **{"b.sh": "# never: dotnet nuget add source x\n"}), SOURCES, None),
}
COMMANDS = ("dotnet build -p:RestoreSources=https://e.example", "dotnet restore --configfile /tmp/e.config", "dotnet restore \\\n  --source https://e.example",
            "dotnet test --source https://e.example", "dotnet workload install x --source https://e.example", "nuget restore -Source https://e.example",
            "dotnet restore -s=https://e.example", "dotnet restore --source:https://e.example", "msbuild /restore /p:A=1;RestoreAdditionalProjectSources=https://e.example",
            "dotnet restore -p:RestoreConfigFile=/tmp/e.config")
UPLOADS = ("dotnet nuget push a.nupkg --source https://e.example", "dotnet build -c Release", "dotnet restore --configfile nuget.config")
BROKEN = {
    "global.json": ('{"sdk": "10"}', '{"msbuild-sdks": {"X": 1}}', '{"a": ' + "[" * 100000 + "]" * 100000 + "}"),
    ".config/dotnet-tools.json": ('{"tools": {"x": "1.0"}}', '{"tools": []}'),
}


class AsTheToolsResolve(Case):
    def judged(self, files: dict, check: str, tail: str = "") -> tuple[int, str]:
        for path in [p for p in self.root.rglob("*") if p.is_file()]:
            path.unlink()
        for name, text in {**files, ".sec-skills/supply-chain.md": HEAD + tail + "---\n"}.items():
            self.write(name, text)
        return self.run_cli("check", check)

    def agree(self, cases: dict, tail: str = "") -> None:
        for name, (files, check, wanted) in cases.items():
            with self.subTest(name):
                code, out = self.judged(files, check, tail)
                self.assertEqual(code, common.EXIT_CLEAN if wanted is None else common.EXIT_FINDINGS, out)
                rows = "\n".join(re.findall(r"^\| \d+ \|.*$", out, re.MULTILINE))
                self.assertIn(wanted or "", rows)

    def test_gradle(self):
        self.agree(GRADLE)

    def test_gradle_with_lock_files(self):
        self.agree(GRADLE_LOCKED, "pinning: lock-file\n")

    def test_maven(self):
        self.agree(MAVEN)

    def test_nuget(self):
        self.agree(DOTNET)

    def test_commands_that_give_a_source(self):
        self.agree({c: (net(FIXED, **{"b.sh": c + "\n"}), SOURCES, "b.sh:1") for c in COMMANDS})
        self.agree({c: (net(FIXED, **{"b.sh": c + "\n"}), SOURCES, None) for c in UPLOADS})

    def test_an_import_nobody_can_follow_is_said(self):
        _, out = self.judged(net('<Import Project="$(Other)x.props"/>' + FIXED), PINS)
        self.assertIn("a.csproj:2 imports $(Other)x.props, which was not followed", out)

    def test_each_build_needs_its_wrapper(self):
        files = {"build.gradle": "", "examples/x/build.gradle": "", "examples/x/gradlew": "", "examples/x/gradle/wrapper/gradle-wrapper.properties": WRAPPER}
        self.agree({"below only": (files, TOOL, "build.gradle:1")})
        self.agree({"above": ({"x/build.gradle": "", "gradlew": "", "gradle/wrapper/gradle-wrapper.properties": WRAPPER}, TOOL, None)})

    def test_a_properties_file_as_java_reads_it(self):
        files = gradle(CENTRAL + USES, **{"gradle/wrapper/gradle-wrapper.properties": WRAPPER + "distribution\\u0055rl=https\\://evil.\\\n   example/g-8.14.zip\n"})
        self.agree({"escape and continuation": (files, SOURCES, "https://evil.example/g-8.14.zip")})

    def test_one_exception_does_not_cover_every_unread_repository(self):
        tail = 'decisions_dir: docs\nexceptions:\n  - {rule: SEC-S2, subject: "maven { url = one() }", decision: A1}\n'
        files = gradle("repositories {\n maven { url = one() }\n maven { url = two() }\n}\n" + USES,
                       **{"docs/1.md": "---\nid: A1\nstatus: accepted\nrealizes: [SEC-S2]\n---\n"})
        code, out = self.judged(files, SOURCES, tail)
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn("maven { url = two() }", out)

    def config(self, tail: str) -> tuple[int, str]:
        self.judged(net(FIXED), PINS)
        self.write(".sec-skills/supply-chain.md", HEAD + tail + "---\n")
        return self.run_cli("config")

    def test_config_refuses_what_a_check_could_not_use(self):
        added = '  - {key: x, url: "https://x.example", origin: added, decision: A1}\n'
        for tail in ("sdk_roll_forward: banana\n", 'vulnerability_command: "scan ."\n', "vulnerability_proof:\n  - {ecosystem: nuget}\n", added):
            with self.subTest(tail):
                self.assertEqual(self.config(tail)[0], common.EXIT_NOT_RUN)

    def test_config_names_the_sdk_value_nobody_chose(self):
        self.config("")
        self.write(".sec-skills/supply-chain.md", HEAD.replace("sdk_roll_forward: latestFeature\n", "") + "---\n")
        self.assertRegex(self.run_cli("config")[1], "not chosen yet:.*sdk_roll_forward")

    def test_the_subject_of_a_wrapper_names_its_folder(self):
        files = {"sub/build.gradle": "", "sub/gradlew": "", "sub/gradle/wrapper/gradle-wrapper.properties": WRAPPER.split("\n")[0] + "\n"}
        waived = 'decisions_dir: docs\nexceptions:\n  - {rule: SEC-S5, subject: "Gradle: sub", decision: A1}\n'
        decision = {"docs/1.md": "---\nid: A1\nstatus: accepted\nrealizes: [SEC-S5]\n---\n"}
        self.assertEqual(self.judged(files, TOOL)[0], common.EXIT_FINDINGS)
        self.assertEqual(self.judged({**files, **decision}, TOOL, waived)[0], common.EXIT_CLEAN)

    def test_a_file_that_cannot_be_handled_is_not_run(self):
        """A traceback exits with 1, which would say findings."""
        for name, texts in BROKEN.items():
            for text in texts:
                with self.subTest(text[:40]):
                    self.assertEqual(self.judged(net(FIXED, **{name: text}), PINS)[0], common.EXIT_NOT_RUN)
        for text in ("[libraries]\na = []\n", '[libraries]\na = { module = "g:a", version = true }\n'):
            self.assertEqual(self.judged(gradle(CENTRAL, **{"gradle/libs.versions.toml": text}), PINS)[0], common.EXIT_NOT_RUN)
        self.assertEqual(self.judged(gradle("{" * 1200 + "}" * 1200), PINS)[0], common.EXIT_NOT_RUN)


if __name__ == "__main__":
    unittest.main()
