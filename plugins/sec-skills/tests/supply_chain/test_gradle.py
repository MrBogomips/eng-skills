"""What the supply chain checks read in Gradle projects, and what they say of the declarations they cannot read."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from test_maven import MavenCase
from test_supply_chain import common, sc

from supply_text import Toml  # noqa: E402

FIXTURE = Path(__file__).resolve().parents[2] / "evals" / "fixtures" / "museum-gradle"
CENTRAL_ONLY = "repositories { mavenCentral() }\n"


class GradleCase(MavenCase):
    def survey(self) -> dict[str, tuple[str | None, str]]:
        """name -> (version, form) of every dependency."""
        out = self.run_cli("survey")[1]
        rows = re.findall(r'name: "([^"]+)", version: (?:null|"([^"]*)"), form: (\w+)', out)
        return {name: (version or None, form) for name, version, form in rows}

    def unread(self, text: str, name: str = "build.gradle.kts") -> list[str]:
        self.write(name, text)
        return [t for _, _, t in self.found("pinned-versions") if "not read" in t]


class Declarations(GradleCase):
    def test_every_way_to_write_a_package(self):
        self.write("gradle.properties", "nettyVersion=4.1.0\n")
        self.write("build.gradle", """
            ext { coreVersion = '1.0'; versions = [slf: '2.0.1'] }
            def one = '1.1'
            dependencies {
                implementation 'g:a:1.0'          // 'g:comment:1.0'
                implementation "g:b:$coreVersion", "g:c:${versions.slf}"
                api group: 'g', name: 'd', version: '1.+'
                testImplementation(group: 'g', name: 'e', version: one)
                implementation('g:f:1.0') { exclude group: 'x', module: 'y' }
                implementation('g:h') { version { strictly '[1.7, 1.8[' } }
                runtimeOnly 'g:i:1.0:linux@jar', project(':core')
                implementation files('libs/x.jar')
                implementation "g:j:" + nettyVersion
                implementation platform('g:bom:1.0')
                implementation 'g:managed'
                implementation 'g:k:1.7!!'
                constraints { implementation 'g:l:latest.integration' }
                implementation('g:m:1.0') { changing = true }
                compileOnly gradleApi()
            }
            configurations.all { resolutionStrategy { force 'g:forced:3.0' } }
            """)
        self.assertEqual(self.survey(), {
            "g:a": ("1.0", "plain"), "g:b": ("1.0", "plain"), "g:c": ("2.0.1", "plain"), "g:d": ("1.+", "floating"), "g:e": ("1.1", "plain"),
            "g:f": ("1.0", "plain"), "g:h": ("[1.7, 1.8[", "range"), "g:i": ("1.0", "plain"), "g:j": ("4.1.0", "plain"), "g:bom": ("1.0", "plain"),
            "g:managed": (None, "managed"), "g:k": ("1.7!!", "plain"), "g:l": ("latest.integration", "floating"),
            "g:m": ("latest.changing", "floating"), "g:forced": ("3.0", "plain")})
        self.assertEqual([t for _, _, t in self.found("pinned-versions") if "not read" in t], [])

    def test_kotlin_ways(self):
        self.write("buildSrc/src/main/kotlin/Deps.kt", 'object Deps { const val core = "g:core:2.0"\n const val open = "g:open:2.+" }\n')
        self.write("build.gradle.kts", """
            val v by extra("1.5")
            plugins {
                kotlin("jvm") version "2.1.0"
                id("org.acme.tool") version "1.+" apply false
                `java-library`
                application
            }
            dependencies {
                implementation(kotlin("stdlib"))
                "implementation"("g:a:$v")
                implementation(group = "g", name = "b", version = "[1,2)")
                implementation(Deps.core)
                api(Deps.open)
                implementation(projects.core)
            }
            kotlin { sourceSets { val commonMain by getting { dependencies { implementation("g:c:1.0-SNAPSHOT") } } } }
            """)
        self.assertEqual(self.survey(), {
            "org.jetbrains.kotlin.jvm": ("2.1.0", "plain"), "org.acme.tool": ("1.+", "floating"), "org.jetbrains.kotlin:kotlin-stdlib": (None, "managed"),
            "g:a": ("1.5", "plain"), "g:b": ("[1,2)", "range"), "g:core": ("2.0", "plain"), "g:open": ("2.+", "floating"), "g:c": ("1.0-SNAPSHOT", "floating")})

    def test_what_cannot_be_read_is_a_finding(self):
        for line in ("implementation(findDep(\"x\"))", "listOf(\"a\", \"b\").forEach { implementation(it) }", "implementation(libs.missing)",
                     "implementation(Deps.unknown)"):
            with self.subTest(line=line):
                self.assertEqual(len(self.unread(f"dependencies {{\n    {line}\n}}\n")), 1)

    def test_a_version_nobody_wrote_down_is_not_fixed(self):
        self.write("build.gradle", 'dependencies { implementation "g:a:$fromSomewhere" }\n')
        self.assertIn("cannot resolve", self.found("pinned-versions")[0][2])

    def test_a_block_not_closed_is_not_run(self):
        self.write("build.gradle", "dependencies {\n")
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_NOT_RUN)
        self.assertIn("build.gradle:1: a block is not closed", out)

    def test_a_brace_in_a_string_or_a_comment_is_not_a_block(self):
        self.write("build.gradle", "def a = '{'\n// }\n/* { */\ndependencies { implementation 'g:a:1.+' }\n")
        self.assertEqual(len(self.found("pinned-versions")), 1)


CATALOG = """
[versions]
core = "1.0"          # a comment with "quotes"
rich = { strictly = "[1.7, 1.8[", prefer = "1.7.25" }
[libraries]
my-lib_one = { module = "g:one", version.ref = "core" }
two = { group = "g", name = "two", version = "2.+" }
three = "g:three:3.0"
four.module = "g:four"
four.version.ref = "rich"
five = { module = "g:five" }
unused = "g:unused:1.0"
[bundles]
both = [
  "two",
  "three",
]
[plugins]
tool = "org.tool:4.0"
"""


class Catalog(GradleCase):
    def setUp(self):
        super().setUp()
        self.write("gradle/libs.versions.toml", CATALOG)

    def test_every_form_through_its_accessors(self):
        self.write("build.gradle.kts", "plugins { alias(libs.plugins.tool) }\n" + CENTRAL_ONLY + "dependencies {\n  api(libs.my.lib.one)\n"
                   "  implementation(libs.bundles.both)\n  implementation(libs.four)\n  implementation(platform(libs.five.get()))\n}\n")
        self.assertEqual(self.survey(), {"org.tool": ("4.0", "plain"), "g:one": ("1.0", "plain"), "g:two": ("2.+", "floating"),
                                         "g:three": ("3.0", "plain"), "g:four": ("[1.7, 1.8[", "range"), "g:five": (None, "managed")})
        self.assertIn("in a catalog and used by no build file: unused at gradle/libs.versions.toml:12", self.run_cli("survey")[1])
        self.assertEqual(self.found("pinned-versions")[0][1], "gradle/libs.versions.toml:7")

    def test_a_line_outside_the_subset_is_not_run(self):
        self.write("build.gradle", "dependencies { implementation(libs.two) }\n")
        self.write("gradle/libs.versions.toml", CATALOG + "what is this\n")
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_NOT_RUN)
        self.assertIn("libs.versions.toml:20: line not understood", out)

    def test_toml_values(self):
        read = Toml("t", "[a]\nx = 'one' # c\ny = [ 'p', { q = true, 'r s' = \"t\" } ]\n").tables
        self.assertEqual(read, {"a": {"x": "one", "y": ["p", {"q": True, "r s": "t"}]}})


class LockFile(GradleCase):
    def test_every_package_has_a_line_in_the_lock_of_its_module(self):
        self.write(".sec-skills/supply-chain.md", (self.root / ".sec-skills/supply-chain.md").read_text().replace("exact-version", "lock-file"))
        build = "plugins { id 'org.tool' version '1.+' }\ndependencies { implementation 'g:a:1.+' }\n"
        self.write("m/build.gradle", build)
        self.assertEqual(["no build file turns on dependency locking" in t for _, _, t in self.found("pinned-versions")], [False, True])
        self.write("build.gradle", "allprojects { dependencyLocking { lockAllConfigurations() } }\n")
        self.assertIn("g:a: m/gradle.lockfile holds no version for it", [t for _, _, t in self.found("pinned-versions")])
        self.write("m/gradle.lockfile", "# c\ng:a:1.4=compileClasspath\nempty=\n")
        self.assertEqual([t.split(":")[0] for _, _, t in self.found("pinned-versions")], ["org.tool"])       # plugins are not in this file


class Repositories(GradleCase):
    def rules(self, build: str, settings: str = "") -> list[str]:
        self.write("settings.gradle.kts", settings)
        self.write("build.gradle.kts", build + 'dependencies { implementation("g:a:1.0") }\n')
        return [f"{r} {t}" for r, _, t in self.found("declared-sources")]

    def test_central_alone(self):
        self.assertEqual(self.rules(CENTRAL_ONLY), [])
        self.assertEqual(self.rules("", "dependencyResolutionManagement { " + CENTRAL_ONLY + "}\n"), [])

    def test_every_way_to_write_an_address(self):
        ways = ['maven("https://x.example/m")', 'maven { url = uri("https://x.example/m") }', 'maven { setUrl("https://x.example/m") }',
                'maven(url = "https://x.example/m")', 'maven { name = "x"; url = uri(address) }', "maven { url 'https://x.example/m' }",
                "maven {\n credentials { username = \"u\" }\n url = uri(\"https://x.example/m\")\n}", 'ivy { url = uri("https://x.example/m") }']
        for way in ways:
            with self.subTest(way=way):
                found = self.rules(f'val address = "https://x.example/m"\nrepositories {{\n {way}\n}}\n')
                self.assertEqual(len(found), 1, found)
                self.assertIn("https://x.example/m", found[0])

    def test_an_address_that_cannot_be_read_is_a_finding(self):
        self.assertIn("repository not read", self.rules("repositories { mavenCentral()\n maven { url = uri(secret()) }\n}\n")[0])

    def test_no_repository_anywhere(self):
        self.assertIn("no repository found", self.rules("")[0])

    def test_the_local_repository_of_the_machine(self):
        found = self.rules("repositories { mavenCentral()\n mavenLocal() }\n")
        self.assertIn("SEC-S2 mavenLocal() takes packages from the machine that builds", found)

    def test_who_serves_what(self):
        self.write(".sec-skills/supply-chain.md", (self.root / ".sec-skills/supply-chain.md").read_text().replace(
            "origin: setup}\n", 'origin: setup}\n  - {key: x, url: "https://x.example", origin: setup}\n'))
        x, only = 'maven { url = uri("https://x.example") }', 'maven { url = uri("https://x.example")\n content { includeGroup("org.x") } }'
        exclusive = f'exclusiveContent {{ forRepository {{ {x} }}\n filter {{ includeGroup("org.x") }} }}'
        self.assertEqual(len(self.rules(f"repositories {{ mavenCentral()\n {x} }}\n")), 1)
        self.assertEqual(len(self.rules(f"repositories {{ mavenCentral()\n {only} }}\n")), 1)      # Central is asked first, for anything
        self.assertEqual(self.rules(f"repositories {{ {only}\n mavenCentral() }}\n"), [])
        self.assertEqual(self.rules(f"repositories {{ mavenCentral()\n {exclusive} }}\n"), [])

    def test_the_settings_can_overrule_the_modules(self):
        settings = "dependencyResolutionManagement {\n repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)\n repositories { mavenCentral() }\n}\n"
        self.assertEqual(self.rules("", settings), [])

    def test_plugins_come_from_the_portal_unless_the_settings_say_otherwise(self):
        build = 'plugins { id("org.tool") version "1.0" }\n' + CENTRAL_ONLY
        self.assertIn("source gradlePluginPortal", self.rules(build)[0])
        self.assertEqual(self.rules(build, "pluginManagement { repositories { mavenCentral() } }\n"), [])

    def test_where_packages_are_published_is_not_a_source(self):
        self.assertEqual(self.rules(CENTRAL_ONLY + 'publishing { repositories { maven { url = uri("https://up.example") } } }\n'), [])

    def test_scripts_from_the_network_and_on_the_command_line(self):
        self.write("ci.sh", "./gradlew -I /tmp/init.gradle build\n./gradlew --init-script ci/init.gradle build\n")
        self.write("ci/init.gradle", "")
        found = self.rules(CENTRAL_ONLY + 'apply(from = "https://x.example/a.gradle")\n')
        self.assertEqual(len(found), 2, found)


class Fixture(unittest.TestCase):
    def test_every_open_version_and_repository_of_the_fixture(self):
        gradle = sc.Repo(FIXTURE).readers[0]
        self.assertEqual({f.subject for f in gradle.pinned("exact-version")}, {"com.google.guava:guava", "org.jsoup:jsoup", "org.slf4j:slf4j-api"})
        self.assertEqual({s.key for s in gradle.sources()}, {"mavenCentral", "jitpack.io", "mavenLocal", "gradlePluginPortal"})
        self.assertEqual(gradle.unread(), [])


if __name__ == "__main__":
    unittest.main()
