"""What the supply chain checks read in Maven projects."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from test_supply_chain import Case, common, sc

FIXTURE = Path(__file__).resolve().parents[2] / "evals" / "fixtures" / "cinema-maven"
CENTRAL = "https://repo.maven.apache.org/maven2"
TAILORING = f"""---
pinning: exact-version
sources:
  - {{key: central, url: "{CENTRAL}", origin: setup}}
---
"""


def dep(name: str, version: str = "", tag: str = "dependency", more: str = "") -> str:
    group, artifact = name.split(":")
    return (f"<{tag}><groupId>{group}</groupId><artifactId>{artifact}</artifactId>"
            + (f"<version>{version}</version>" if version else "") + more + f"</{tag}>")


def pom(body: str, name: str = "app", parent: str = "") -> str:
    return f"<project>\n{parent}<groupId>org.example</groupId><artifactId>{name}</artifactId><version>1.0</version>\n{body}\n</project>\n"


class MavenCase(Case):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        self.write(".sec-skills/supply-chain.md", TAILORING)

    def found(self, check: str) -> list[tuple[str, str, str]]:
        """(rule, where, finding) of a check that ran."""
        code, out = self.run_cli("check", check)
        self.assertNotEqual(code, common.EXIT_NOT_RUN, out)
        return re.findall(r"^\| \d+ \| \w+ \| (SEC-S\d) \| `([^`]+)` \| (.*?) \| ", out, re.MULTILINE)

    def pinned(self, *declared: str, **files: str) -> list[str]:
        self.write("pom.xml", pom("<dependencies>\n" + "\n".join(declared) + "\n</dependencies>"))
        return [text for _, _, text in self.found("pinned-versions")]


class Versions(MavenCase):
    def test_forms(self):
        moving = ["RELEASE", "LATEST", "1.0-SNAPSHOT", "[1.0,2.0)", "(,1.0]", "[1.0],[1.2]", "${unknown}"]
        fixed = ["1.2.3", "[1.2.3]", "33.4.8-jre", "2.0.0.RELEASE", "2024.0.1"]
        texts = self.pinned(*(dep(f"g:m{i}", v) for i, v in enumerate(moving)), *(dep(f"g:f{i}", v) for i, v in enumerate(fixed)))
        self.assertEqual([t.split(":")[1] for t in texts], [f"m{i}" for i in range(len(moving))])

    def test_a_version_from_a_bom_is_neither_a_finding_nor_invented(self):
        self.assertEqual(self.pinned(dep("g:managed")), [])
        self.assertIn('version: null, form: managed', self.run_cli("survey")[1])

    def test_the_parent_gives_versions_and_properties(self):
        self.write("pom.xml", pom(f"<properties><v>1.+x</v><w>LATEST</w></properties><dependencyManagement><dependencies>\n{dep('g:a', '${w}')}\n"
                                  "</dependencies></dependencyManagement>", "top"))
        parent = "<parent><groupId>org.example</groupId><artifactId>top</artifactId><version>1.0</version></parent>"
        self.write("m/pom.xml", pom(f"<dependencies>{dep('g:a')}{dep('g:b', '${w}')}{dep('org.example:top')}</dependencies>", "m", parent))
        found = self.found("pinned-versions")
        self.assertEqual([w for _, w, _ in found], ["pom.xml:4", "m/pom.xml:3"])          # each at its own place, once
        self.assertIn('where: "m/pom.xml:3 (version at pom.xml:4)"', self.run_cli("survey")[1])

    def test_a_profile_can_change_a_version_and_add_a_package(self):
        self.write("pom.xml", pom(f"<properties><v>1.0</v></properties><dependencies>{dep('g:a', '${v}')}</dependencies><profiles><profile>"
                                  f"<properties><v>LATEST</v></properties><dependencies>{dep('g:b', 'RELEASE')}</dependencies></profile></profiles>"))
        self.assertEqual([t.split(":")[1] for _, _, t in self.found("pinned-versions")], ["a", "b"])

    def test_plugins(self):
        inner = f"<dependencies>{dep('g:in-plugin', 'LATEST')}</dependencies>"
        self.write("pom.xml", pom("<build><pluginManagement><plugins>" + dep("g:managed", "1.0", "plugin") + "</plugins></pluginManagement><plugins>"
                                  + dep("g:managed", "", "plugin") + dep("g:bare", "", "plugin", inner)
                                  + "<plugin><artifactId>maven-jar-plugin</artifactId></plugin></plugins></build>"))
        self.assertEqual(sorted(t.split(": ")[0] for _, _, t in self.found("pinned-versions")),
                         ["g:bare", "g:in-plugin", "org.apache.maven.plugins:maven-jar-plugin"])

    def test_a_plugin_a_parent_outside_the_project_may_fix_is_said_and_not_judged(self):
        parent = dep("org.springframework.boot:spring-boot-starter-parent", "3.5.0", "parent")
        self.write("pom.xml", pom("<build><plugins>" + dep("org.springframework.boot:spring-boot-maven-plugin", "", "plugin") + "</plugins></build>",
                                  parent=parent))
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_CLEAN, out)
        self.assertIn("spring-boot-maven-plugin at pom.xml:3 writes no version: whether the parent of the project fixes it was not read", out)

    def test_extensions_and_annotation_processors(self):
        self.write(".mvn/extensions.xml", f"<extensions>\n{dep('g:ext', 'LATEST', 'extension')}\n</extensions>")
        paths = f"<configuration><annotationProcessorPaths>{dep('g:proc', 'LATEST', 'path')}</annotationProcessorPaths></configuration>"
        self.write("pom.xml", pom(f"<build><plugins>{dep('g:p', '1', 'plugin', paths)}</plugins></build>"))
        self.assertEqual(sorted(t.split(": ")[0] for _, _, t in self.found("pinned-versions")), ["g:ext", "g:proc"])

    def test_a_property_that_names_itself_ends(self):
        self.write("pom.xml", pom(f"<properties><v>${{v}}</v></properties><dependencies>{dep('g:a', '${v}')}</dependencies>"))
        self.assertEqual(len(self.found("pinned-versions")), 1)


REPO = "<repositories><repository><id>{0}</id><url>{1}</url></repository></repositories>"


class Repositories(MavenCase):
    def test_central_alone_is_a_source_to_declare(self):
        self.write("pom.xml", pom(""))
        self.assertEqual(self.found("declared-sources"), [])
        self.write(".sec-skills/supply-chain.md", TAILORING.replace(CENTRAL, "https://mirror.example/maven"))
        self.assertEqual([(r, w) for r, w, _ in self.found("declared-sources")], [("SEC-S2", "pom.xml:1")])

    def test_a_second_repository_needs_its_groups(self):
        self.write("pom.xml", pom(REPO.format("extra", "https://extra.example/maven")))
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("---\n", "---\n", 1).replace(
            "origin: setup}\n", 'origin: setup}\n  - {key: extra, url: "https://extra.example/maven/", origin: setup}\n'))
        self.assertEqual([r for r, _, _ in self.found("declared-sources")], ["SEC-S4"])
        self.write(".mvn/maven.config", "-Daether.remoteRepositoryFilter.groupId=true\n"
                                        "-Daether.remoteRepositoryFilter.groupId.basedir=${session.rootDirectory}/.mvn/rrf/\n")
        self.write(".mvn/rrf/groupId-extra.txt", "\n")
        self.assertEqual([r for r, _, _ in self.found("declared-sources")], ["SEC-S4"])          # an empty list
        self.write(".mvn/rrf/groupId-extra.txt", "org.extra\n")
        self.assertEqual(self.found("declared-sources"), [])

    def test_plugin_and_profile_repositories_and_a_parent_s(self):
        plugin = "<pluginRepositories><pluginRepository><id>p</id><url>https://p.example</url></pluginRepository></pluginRepositories>"
        self.write("pom.xml", pom(f"<profiles><profile>{REPO.format('q', 'https://q.example')}</profile></profiles>{plugin}"))
        self.assertEqual(sorted(t for r, _, t in self.found("declared-sources") if r == "SEC-S2"),
                         ["source p (https://p.example) is not declared", "source q (https://q.example) is not declared"])

    def test_a_mirror_of_everything_in_the_project_is_the_one_source(self):
        self.write("pom.xml", pom(REPO.format("extra", CENTRAL + "/x")))
        self.write("ci/settings.xml", "<settings><mirrors><mirror><id>m</id><mirrorOf>*</mirrorOf><url>https://m.example</url></mirror></mirrors></settings>")
        self.write(".mvn/maven.config", "-s\nci/settings.xml\n")
        found = self.found("declared-sources")
        self.assertNotIn("SEC-S4", [r for r, _, _ in found])
        self.assertIn("source m (https://m.example) is not declared", [t for _, _, t in found])

    def test_settings_given_on_the_command_line(self):
        self.write("pom.xml", pom(""))
        self.write(".github/workflows/ci.yml", "- run: mvn -B -s /etc/settings.xml verify\n- run: mvn -B -Dstyle.color=never verify\n")
        self.assertEqual([w for _, w, _ in self.found("declared-sources")], [".github/workflows/ci.yml:1"])

    def test_a_wrapper_that_downloads_from_elsewhere(self):
        self.write("pom.xml", pom(""))
        self.write(".mvn/wrapper/maven-wrapper.properties", "distributionUrl=https\\://m.example/apache-maven-3.9.9-bin.zip\n")
        self.assertIn("SEC-S2", [r for r, _, _ in self.found("declared-sources")])


class Toolchain(MavenCase):
    def test_wrapper(self):
        self.write("pom.xml", pom(""))
        url = "distributionUrl=https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.9.9/apache-maven-3.9.9-bin.zip\n"
        self.assertEqual([w for _, w, _ in self.found("toolchain")], ["pom.xml:1"])
        self.write(".mvn/wrapper/maven-wrapper.properties", url)
        self.assertIn("mvnw is missing", self.found("toolchain")[0][2])
        self.write("mvnw", "")
        for text, count in ((url, 1), (url + "distributionSha256Sum=abc\n", 1), (url + "distributionSha256Sum=" + "a" * 64 + "\n", 0)):
            self.write(".mvn/wrapper/maven-wrapper.properties", text)
            self.assertEqual(len(self.found("toolchain")), count, text)


class Fixture(unittest.TestCase):
    def test_every_open_version_and_repository_of_the_fixture(self):
        maven = sc.Repo(FIXTURE).readers[0]
        self.assertEqual({f.subject for f in maven.pinned("exact-version")},
                         {"org.jsoup:jsoup", "com.google.zxing:core", "org.codehaus.mojo:exec-maven-plugin"})
        self.assertEqual({s.key for s in maven.sources()}, {"central", "jitpack"})


class Licenses(MavenCase):
    def test_from_the_local_repository_and_its_parents(self):
        self.pinned(dep("org.a:one", "1.0"), dep("org.a:two", "1.0"), dep("org.a:three", "1.0"))
        cache = "cache/org/a/"
        self.write(cache + "one/1.0/one-1.0.pom", "<project><licenses><license><name>MIT</name></license></licenses></project>")
        self.write(cache + "two/1.0/two-1.0.pom", "<project>" + dep("org.a:base", "7", "parent") + "</project>")
        self.write(cache + "base/7/base-7.pom", "<project><licenses><license><name>Apache-2.0</name></license></licenses></project>")
        self.write(cache + "three/1.0/three-1.0.pom", "<project>" + dep("../..:x", "7", "parent") + "</project>")
        out = self.run_cli("survey", "--maven-repo", str(self.root / "cache"))[1]
        self.assertEqual(re.findall(r'name: "org.a:\w+".*license: "([^"]+)"', out), ["MIT", "Apache-2.0", "none declared"])


class Inherited(MavenCase):
    PARENT = "<parent><groupId>org.example</groupId><artifactId>top</artifactId><version>1.0</version></parent>"

    def family(self, top: str, child: str) -> list[str]:
        self.write("pom.xml", pom(top, "top"))
        self.write("a/pom.xml", pom(child, "a", self.PARENT))
        return [f"{where} {text}" for _, where, text in self.found("pinned-versions")]

    def test_a_child_that_changes_the_property_of_a_managed_version(self):
        managed = f"<dependencyManagement><dependencies>{dep('q:z', '${v}')}</dependencies></dependencyManagement>"
        found = self.family(f"<properties><v>1.0</v></properties>{managed}",
                            f"<properties><v>RELEASE</v></properties><dependencies>{dep('q:z')}</dependencies>")
        self.assertEqual(len(found), 1)
        self.assertIn("a/pom.xml", found[0])
        found = self.family(f"<properties><v>RELEASE</v></properties>{managed}", f"<dependencies>{dep('q:z')}</dependencies>")
        self.assertEqual(len(found), 1)             # once, where it is managed

    def test_a_plugin_whose_version_is_in_the_plugins_of_the_parent(self):
        plugins = "<build><plugins>{}</plugins></build>"
        self.assertEqual(self.family(plugins.format(dep("q:z", "1.0", "plugin")), plugins.format(dep("q:z", "", "plugin"))), [])


class Commands(MavenCase):
    def sources(self, line: str, name: str = "ci.sh") -> list:
        self.write("pom.xml", pom(""))
        self.write(name, line)
        return self.found("declared-sources")

    def test_one_command_over_several_lines(self):
        self.assertEqual([w for _, w, _ in self.sources("echo\nmvn verify \\\n  -s /tmp/x.xml\n")], ["ci.sh:2"])

    def test_the_option_of_another_command(self):
        for line in ("mvn verify && curl -s https://x", "mvn verify; grep -s x y", "mvn verify | tee -s x"):
            self.assertEqual(self.sources(line), [], line)

    def test_other_files_that_hold_commands(self):
        for name in ("Dockerfile", "docker/Dockerfile.ci", "Makefile", "Jenkinsfile"):
            self.assertEqual(len(self.sources("RUN mvn -s /tmp/other.xml verify\n", name)), 1, name)
            (self.root / name).unlink()


if __name__ == "__main__":
    unittest.main()
