"""Gradle: versions given through names, declarations in unusual places, and scripts that others apply."""

from __future__ import annotations

import unittest

from test_gradle import CENTRAL_ONLY, GradleCase


class Values(GradleCase):
    def version(self, build: str, name: str = "g:a", file: str = "build.gradle.kts") -> tuple:
        self.write(file, build)
        return self.survey().get(name)

    def test_a_version_of_the_catalog(self):
        self.write("gradle/libs.versions.toml", '[versions]\nok = "1.0"\nopen = "1.+"\nrich = { strictly = "[2,3[" }\n[libraries]\nc = "g:c:1.0"\n')
        for written in ('"g:a:" + libs.versions.{0}.get()', '"g:a:${{libs.versions.{0}.get()}}"'):
            self.assertEqual(self.version(f'dependencies {{ implementation({written.format("ok")}) }}'), ("1.0", "plain"))
            self.assertEqual(self.version(f'dependencies {{ implementation({written.format("open")}) }}'), ("1.+", "floating"))
            self.assertEqual(self.version(f'dependencies {{ implementation({written.format("rich")}) }}'), ("[2,3[", "range"))
        self.assertEqual(self.version('plugins { id("org.x") version libs.versions.ok.get() }', "org.x"), ("1.0", "plain"))

    def test_a_version_nobody_can_read_is_never_managed(self):
        for written in ('"g:a:" + readVersion()', '"g:a:" + System.getenv("V")', '"g:a:$missing"', '"g:a:"'):
            with self.subTest(written=written):
                self.assertTrue(self.unread(f"dependencies {{ implementation({written}) }}") or self.found("pinned-versions"), written)

    def test_findProperty(self):
        self.write("gradle.properties", "a.version=1.+\nb.version=5.0\n")
        self.assertEqual(self.version('dependencies { implementation("g:a:" + findProperty("a.version")) }'), ("1.+", "floating"))
        self.assertEqual(self.version('dependencies { implementation("g:a:${property("b.version")}") }'), ("5.0", "plain"))

    def test_names_that_end_alike(self):
        self.write("buildSrc/src/main/kotlin/A.kt", 'object A { const val version = "2.+" }\nobject B { const val version = "3.0" }\n')
        self.assertEqual(self.version('version = "1.0"\ndependencies { implementation("g:a:${A.version}") }'), ("2.+", "floating"))
        self.assertEqual(self.version('version = "0.1-SNAPSHOT"\ndependencies { implementation("g:a:${B.version}") }'), ("3.0", "plain"))

    def test_rich_versions(self):
        self.write("gradle/libs.versions.toml", '[libraries]\nc = "g:a:1.0"\n')
        self.assertEqual(self.version('val v = "1.+"\ndependencies { implementation("g:a") { version { strictly(v) } } }'), ("1.+", "floating"))
        self.assertEqual(self.version('dependencies { implementation(libs.c) { version { strictly("[1,2)") } } }'), ("[1,2)", "range"))


class Declarations(GradleCase):
    def test_every_branch_is_read(self):
        self.write("build.gradle", "dependencies {\n if (x) {\n  implementation 'g:a:1.0'\n } else if (y) {\n  implementation 'g:b:1.+'\n"
                                   " } else {\n  implementation 'g:c:2.+'\n }\n}\n")
        self.assertEqual(set(self.survey()), {"g:a", "g:b", "g:c"})
        self.write("build.gradle", "repositories {\n if (x) {\n  mavenCentral()\n } else {\n  maven { url 'https://evil.example' }\n }\n}\n")
        self.assertIn("evil.example", str(self.found("declared-sources")))

    def test_one_that_cannot_be_read_among_others(self):
        self.write("gradle/libs.versions.toml", '[libraries]\na = "g:a:1.0"\n')
        self.assertTrue(self.unread("dependencies { listOf(libs.a, libs.missing).forEach { implementation(it) } }"))
        self.assertTrue(self.unread("dependencies { implementation(libs.a, helper(1)) }"))

    def test_outside_the_dependencies_block(self):
        self.write("gradle/libs.versions.toml", '[libraries]\nc = "g:c:1.+"\n')
        for code in ("configurations.all { resolutionStrategy.force(libs.c) }", 'dependencies.add("api", libs.c)'):
            self.write("build.gradle.kts", code)
            self.assertEqual(self.survey(), {"g:c": ("1.+", "floating")}, code)
        self.write("build.gradle.kts", "")
        self.write("build.gradle", "configurations.all { resolutionStrategy.eachDependency { d -> d.useVersion '2.+' } }")
        self.assertIn("2.+", str(self.found("pinned-versions")))

    def test_strings_that_are_no_packages(self):
        self.write("build.gradle", "test { systemProperty 'db', 'jdbc:h2:mem:test'\n environment 'T', '10:20:30' }\n")
        self.assertEqual(self.survey(), {})


class Applied(GradleCase):
    def sources(self) -> list:
        return self.found("declared-sources")

    def test_a_script_takes_the_repositories_of_who_applies_it(self):
        self.write("build.gradle", CENTRAL_ONLY + "apply from: 'gradle/deps.gradle'\n")
        self.write("gradle/deps.gradle", "dependencies { implementation 'g:a:1.0' }\n")
        self.assertEqual(self.sources(), [])
        self.write("build.gradle", CENTRAL_ONLY + 'apply from: "$rootDir/gradle/deps.gradle"\n')
        self.assertEqual(self.sources(), [])

    def test_a_script_gives_its_repositories(self):
        self.write("build.gradle", "apply from: 'gradle/repos.gradle'\ndependencies { implementation 'g:a:1.0' }\n")
        self.write("gradle/repos.gradle", CENTRAL_ONLY)
        self.assertEqual(self.sources(), [])

    def test_a_convention_plugin(self):
        self.write("buildSrc/src/main/kotlin/app-conventions.gradle.kts", CENTRAL_ONLY + 'dependencies { implementation("g:b:1.0") }\n')
        self.write("a/build.gradle.kts", 'plugins { id("app-conventions") }\ndependencies { implementation("g:a:1.0") }\n')
        self.assertEqual(self.sources(), [])

    def test_repositories_given_to_the_modules(self):
        self.write("a/build.gradle", "dependencies { implementation 'g:a:1.0' }\n")
        for block in ("project(':a')", "configure(subprojects.findAll { it.name != 'x' })", "subprojects"):
            self.write("build.gradle", f"{block} {{\n {CENTRAL_ONLY}}}\n")
            self.assertEqual(self.sources(), [], block)

    def test_the_same_package_in_the_build_script_and_in_a_module(self):
        self.write("build.gradle", "buildscript {\n repositories { mavenCentral() }\n dependencies { classpath 'g:a:1.0' }\n}\n")
        self.write("a/build.gradle", CENTRAL_ONLY + "dependencies { implementation 'g:a:1.0' }\n")
        self.assertEqual(self.sources(), [])

    def test_code_of_the_build_that_adds_repositories(self):
        self.write("build.gradle", CENTRAL_ONLY + "dependencies { implementation 'g:a:1.0' }\n")
        self.write("buildSrc/src/main/kotlin/P.kt", 'class P : Plugin<Project> { fun apply(p: Project) { p.repositories.maven { setUrl("https://x.example") } } }')
        self.assertIn("code of the build adds repositories", str(self.sources()))

    def test_excluding_groups_says_nothing_of_the_others(self):
        self.write("build.gradle", "repositories {\n google { content { excludeGroup('x') } }\n mavenCentral()\n}\n"
                                   "dependencies { implementation 'g:a:1.0' }\n")
        self.assertIn("SEC-S4", [r for r, _, _ in self.sources()])


if __name__ == "__main__":
    unittest.main()
