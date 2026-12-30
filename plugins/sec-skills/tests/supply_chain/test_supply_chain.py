"""Tests of skills/supply-chain/scripts/supply_chain.py. Run: python3 -m unittest discover -s tests"""

from __future__ import annotations

import contextlib
import io
import re
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "supply-chain" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import sec_common as common  # noqa: E402
import supply_chain as sc  # noqa: E402
import supply_nuget  # noqa: E402

NUGET_ORG = "https://api.nuget.org/v3/index.json"
CONFIG = f"""<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
    <add key="nuget.org" value="{NUGET_ORG}" />
  </packageSources>
</configuration>
"""
TAILORING = f"""---
pinning: exact-version   # variant of SEC-S1
sdk_roll_forward: latestFeature
decisions_dir: docs/adr
sources:
  - {{key: nuget.org, url: "{NUGET_ORG}", origin: setup, decision: null}}
---

# Notes
"""


def project(*refs: str, extra: str = "") -> str:
    items = "\n".join(f"    {r}" for r in refs)
    return f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup>
  {extra}
  <ItemGroup>
{items}
  </ItemGroup>
</Project>
"""


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write("nuget.config", CONFIG)
        self.write(".sec-skills/supply-chain.md", TAILORING)
        self.write("global.json", '{\n  "sdk": {\n    "version": "10.0.100",\n    "rollForward": "latestFeature"\n  }\n}\n')

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def run_cli(self, *args: str) -> tuple[int, str]:
        out, self.errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(self.errors):
            code = sc.main([*args, "--root", str(self.root)])
        return code, out.getvalue()


class VersionForm(unittest.TestCase):
    def test_forms(self):
        cases = {None: "none", "": "none", "1.2.3": "plain", "[1.2.3]": "exact", "1.*": "floating",
                 "[1.0,2.0)": "range", "(1.0,)": "range", "$(XunitVersion)": "property", "[1.0, ]": "range"}
        for version, form in cases.items():
            with self.subTest(version=version):
                self.assertEqual(supply_nuget.version_form(version), form)


class PinnedVersions(Case):
    def test_plain_and_exact_versions_give_no_finding(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.2.3" />',
                                                 '<PackageReference Include="B" Version="[2.0.0]" />'))
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_CLEAN)
        self.assertIn("Outcome: no findings on the rules verified", out)
        self.assertNotRegex(out.lower(), r"\bpass(ed)?\b|\bgreen\b")

    def test_floating_range_and_missing_versions_are_findings_with_line(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.*" />',
                                                 '<PackageReference Include="B" Version="[1.0,2.0)" />',
                                                 '<PackageReference Include="C" />'))
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn("Outcome: failed", out)
        self.assertIn('where: "src/App/App.csproj:5"', out)
        self.assertEqual(out.count("rule: SEC-S1"), 3)
        self.assertIn("verdict: {high: 0, medium: 3, low: 0}", out)

    def test_property_versions_are_resolved(self):
        props = "<PropertyGroup><XunitVersion>4.0.4</XunitVersion></PropertyGroup>"
        self.write("src/App/App.csproj", project('<PackageReference Include="xunit.v3" Version="$(XunitVersion)" />',
                                                 extra=props))
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_CLEAN)

    def test_central_package_management(self):
        self.write("Directory.Packages.props", """<Project>
  <PropertyGroup><ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally></PropertyGroup>
  <ItemGroup><PackageVersion Include="A" Version="1.*" /></ItemGroup>
</Project>
""")
        self.write("src/App/App.csproj", project('<PackageReference Include="A" />'))
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn("version at Directory.Packages.props:3", out)

    def test_lock_file_variant(self):
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version", "lock-file"))
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.*" />'))
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_FINDINGS)
        self.write("Directory.Build.props", "<Project><PropertyGroup><RestorePackagesWithLockFile>true"
                   "</RestorePackagesWithLockFile><RestoreLockedMode>true</RestoreLockedMode></PropertyGroup></Project>")
        self.write("src/App/packages.lock.json", "{}")
        self.assertIn("holds no resolved version and hash", self.run_cli("check", "pinned-versions")[1])
        self.write("src/App/packages.lock.json", '{"dependencies": {"net10.0": {"A": {"type": "Direct", "resolved": "1.4.0", "contentHash": "x"}}}}')
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_CLEAN)


class DeclaredSources(Case):
    def setUp(self):
        super().setUp()
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.2.3" />'))

    def test_declared_source_gives_no_finding(self):
        self.assertEqual(self.run_cli("check", "declared-sources")[0], common.EXIT_CLEAN)

    def test_undeclared_source_is_a_finding_at_its_line(self):
        self.write("nuget.config", CONFIG.replace("</packageSources>",
                   '  <add key="other" value="https://other.example/v3/index.json" />\n  </packageSources>'))
        code, out = self.run_cli("check", "declared-sources")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn('rule: SEC-S2, where: "nuget.config:6"', out)
        self.assertIn("rule: SEC-S4", out)  # two sources, no mapping

    def test_missing_clear_lets_machine_sources_in(self):
        self.write("nuget.config", CONFIG.replace("    <clear />\n", ""))
        code, out = self.run_cli("check", "declared-sources")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn("machine-level sources", out)

    def test_source_added_after_setup_needs_a_decision(self):
        extra = '  - {key: mirror, url: "https://mirror.example/v3/index.json", origin: added, decision: null}\n'
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("---\n\n# Notes", extra + "---\n\n# Notes"))
        code, out = self.run_cli("check", "declared-sources")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn('rule: SEC-S3, where: ".sec-skills/supply-chain.md:7"', out)

    def test_mapping_covers_two_sources(self):
        mapping = """  <packageSourceMapping>
    <packageSource key="nuget.org"><package pattern="*" /></packageSource>
    <packageSource key="mirror"><package pattern="Contoso.*" /></packageSource>
  </packageSourceMapping>
</configuration>"""
        cfg = CONFIG.replace("</packageSources>", '  <add key="mirror" value="https://mirror.example/v3/index.json" />'
                             "\n  </packageSources>").replace("</configuration>", mapping)
        self.write("nuget.config", cfg)
        extra = ('  - {key: mirror, url: "https://mirror.example/v3/index.json", origin: added, decision: ADR-12}\n')
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("---\n\n# Notes", extra + "---\n\n# Notes"))
        for decision, expected in (("", common.EXIT_NOT_RUN), ("status: proposed", common.EXIT_FINDINGS),
                                   ("status: accepted\nrealizes: [SEC-S1]", common.EXIT_FINDINGS),
                                   ("status: accepted\nrealizes: [SEC-S3]\nuntil: 2001-01-01", common.EXIT_FINDINGS),
                                   ("status: accepted\nrealizes: [SEC-S3]", common.EXIT_CLEAN)):
            with self.subTest(decision=decision):
                if decision:
                    self.write("docs/adr/0012.md", f"---\nid: ADR-12\n{decision}\n---\n")
                code, out = self.run_cli("check", "declared-sources")
                self.assertEqual(code, expected, out)

    def test_source_on_the_command_line_is_a_finding(self):
        self.write(".github/workflows/ci.yml", "steps:\n  - run: dotnet restore --source https://x.example/v3/index.json\n")
        code, out = self.run_cli("check", "declared-sources")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn('where: ".github/workflows/ci.yml:2"', out)

    def test_restore_sources_property_is_read(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.2.3" />',
                   extra="<PropertyGroup><RestoreSources>https://x.example/v3/index.json</RestoreSources></PropertyGroup>"))
        code, out = self.run_cli("check", "declared-sources")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn("https://x.example/v3/index.json is not declared", out)


    def test_sources_in_the_shared_msbuild_files_are_read(self):
        for name in ("Directory.Build.props", "Directory.Build.targets"):
            with self.subTest(name=name):
                self.write(name, "<Project>\n<PropertyGroup><RestoreAdditionalProjectSources>https://y.example/v3/index.json"
                                 "</RestoreAdditionalProjectSources></PropertyGroup></Project>")
                out = self.run_cli("check", "declared-sources")[1]
                self.assertIn(f'rule: SEC-S2, where: "{name}:2"', out)
                (self.root / name).unlink()

    def test_exception_with_an_accepted_decision_waives_the_finding(self):
        self.write("nuget.config", CONFIG.replace("    <clear />\n", ""))
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("sources:", "exceptions:\n  - {rule: SEC-S2, subject: "
                   "machine-level sources, decision: ADR-3}\nsources:"))
        self.write("docs/adr/0003.md", "---\nid: ADR-3\nstatus: accepted\nrealizes: [SEC-S2]\n---\n")
        code, out = self.run_cli("check", "declared-sources")
        self.assertEqual(code, common.EXIT_CLEAN, out)
        self.assertIn('waived_by: "ADR-3"', out)


class OtherDeclarations(Case):
    def test_packages_config_restores_the_version_it_names(self):
        self.write("src/Old/packages.config", '<packages>\n  <package id="Newtonsoft.Json" version="13.0.3" />\n</packages>')
        out = self.run_cli("survey")[1]
        self.assertIn('name: "Newtonsoft.Json", version: "13.0.3", form: exact, where: "src/Old/packages.config:2"', out)
        for variant in ("bracketed", "lock-file"):
            self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version", variant))
            self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_CLEAN)

    def test_tools_and_sdks_restore_the_version_they_name(self):
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version", "bracketed"))
        self.write(".config/dotnet-tools.json", '{"tools": {"dotnet-ef": {"version": "9.0.0"}}}')
        self.write("src/App/App.csproj", '<Project Sdk="Microsoft.NET.Sdk;My.Sdk/1.2.0" />')
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_CLEAN)

    def test_a_property_belongs_to_the_projects_below_its_file(self):
        self.write("a/Directory.Build.props", "<Project><PropertyGroup><V>1.0.0</V></PropertyGroup></Project>")
        self.write("b/Directory.Build.props", "<Project><PropertyGroup><V>1.*</V></PropertyGroup></Project>")
        for folder in "ab":
            self.write(f"{folder}/App/App.csproj", project('<PackageReference Include="A" Version="$(V)" />'))
        out = self.run_cli("check", "pinned-versions")[1]
        self.assertIn("b/App/App.csproj:5", out)
        self.assertNotIn("a/App/App.csproj:5", out)

    def test_an_imported_file_gives_its_properties(self):
        self.write("eng/Versions.props", "<Project><PropertyGroup><V>1.0.0</V></PropertyGroup></Project>")
        self.write("Directory.Build.props", '<Project><Import Project="$(MSBuildThisFileDirectory)eng\\Versions.props" /></Project>')
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="$(V)" />'))
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_CLEAN)


class Toolchain(Case):
    def setUp(self):
        super().setUp()
        self.write("src/App/App.csproj", project())

    def test_matching_policy(self):
        self.assertEqual(self.run_cli("check", "toolchain")[0], common.EXIT_CLEAN)

    def test_default_roll_forward_is_patch(self):
        self.write("global.json", '{"sdk": {"version": "10.0.100"}}')
        code, out = self.run_cli("check", "toolchain")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertIn("rollForward is patch", out)

    def test_missing_global_json(self):
        (self.root / "global.json").unlink()
        self.assertEqual(self.run_cli("check", "toolchain")[0], common.EXIT_FINDINGS)


class NotRun(Case):
    def test_missing_tailoring_is_not_run(self):
        self.write("src/App/App.csproj", project())
        (self.root / ".sec-skills/supply-chain.md").unlink()
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_NOT_RUN)
        self.assertIn("Outcome: not run", out)
        self.assertIn("not_run: [pinned-versions]", out)

    def test_no_project_is_not_run(self):
        self.assertEqual(self.run_cli("check", "declared-sources")[0], common.EXIT_NOT_RUN)

    def test_broken_xml_is_not_run(self):
        self.write("src/App/App.csproj", "<Project>")
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_NOT_RUN)

    def test_unknown_variant_is_not_run(self):
        self.write("src/App/App.csproj", project())
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version", "whatever"))
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_NOT_RUN)

    def test_missing_roll_forward_is_not_run(self):
        self.write("src/App/App.csproj", project())
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("sdk_roll_forward: latestFeature\n", ""))
        self.assertEqual(self.run_cli("check", "toolchain")[0], common.EXIT_NOT_RUN)


class Formats(Case):
    def test_unknown_nested_keys_in_the_tailoring_are_ignored(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.2.3" />'))
        extra = "consumer_notes:\n  owner: team-a\n  tags:\n    - x\n"
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("sources:", extra + "sources:"))
        self.assertEqual(self.run_cli("check", "declared-sources")[0], common.EXIT_CLEAN)

    def test_short_flags_that_are_not_sources_are_ignored(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.2.3" />'))
        self.write("check.sh", "dotnet test -s test.runsettings\ndotnet pack -s -o out\n")
        self.assertEqual(self.run_cli("check", "declared-sources")[0], common.EXIT_CLEAN)
        self.write("check.sh", "dotnet restore -s https://x.example/v3/index.json\n")
        self.assertEqual(self.run_cli("check", "declared-sources")[0], common.EXIT_FINDINGS)

    def test_bracketed_variant_rejects_bare_versions(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.2.3" />',
                                                 '<PackageReference Include="B" Version="[1.2.3]" />'))
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version", "bracketed"))
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_FINDINGS)
        self.assertEqual(out.count("rule: SEC-S1"), 1)

    def test_every_finding_has_a_path_and_a_line(self):
        self.write("nuget.config", CONFIG.replace("    <clear />\n", "").replace(
            "</packageSources>", '  <add key="b" value="https://b.example/v3/index.json" />\n  </packageSources>'))
        self.write("src/App/App.csproj", project('<PackageReference Include="A" Version="1.*" />'))
        (self.root / "global.json").unlink()
        for check in sc.CHECKS:
            out = self.run_cli("check", check)[1]
            for where in re.findall(r'where: "([^"]+)"', out):
                self.assertRegex(where, r"^[^\s:]+:\d+", f"{check}: {where}")


class CatalogInStep(unittest.TestCase):
    """The rule catalog and the list of checks say the same as the script."""

    SKILL = SCRIPTS.parent

    def test_rules_match_the_catalog(self):
        text = (self.SKILL / "references" / "rules.md").read_text(encoding="utf-8")
        found = re.findall(r"^## (SEC-S\d+) · (\w+)\n\n(.+)$", text, re.MULTILINE)
        self.assertEqual({r: (sev, txt) for r, sev, txt in found}, sc.RULES)

    def test_checks_match_the_list(self):
        text = (self.SKILL / "references" / "checks.md").read_text(encoding="utf-8")
        front = text.split("---")[1]
        ids = re.findall(r"- id: ([\w-]+)\n\s+run: \"([^\"]+)\"\n\s+rules: \[([^\]]*)\]", front)
        self.assertEqual({i: [r.strip() for r in rules.split(",")] for i, _, rules in ids}, sc.CHECK_RULES)
        for i, run, _ in ids:
            self.assertEqual(run, f"python3 .sec-skills/scripts/supply_chain.py check {i}")

    def test_template_is_read_by_the_script(self):
        values, _ = common.read_front_matter(self.SKILL / "assets" / "supply-chain.md")
        self.assertIn(values["pinning"], sc.PINNING_VARIANTS)
        self.assertFalse({"script", "script_version"} & set(values), "keys no script reads")


class EarlierTailoring(Case):
    """Up to 0.3.1 the template had two keys that no script read: a file that still has them works the same."""

    OLD_KEYS = 'script: .sec-skills/scripts/supply_chain.py\nscript_version: "0.4.0"\n---\n\n# Notes'

    def outcomes(self) -> dict:
        commands = [("config",), *(("check", check) for check in sc.CHECK_RULES)]
        return {command: self.run_cli(*command) for command in commands}

    def test_the_old_keys_change_nothing(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="Foo" Version="2.*" />'))
        now = self.outcomes()
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("---\n\n# Notes", self.OLD_KEYS))
        before = self.outcomes()
        code, printed = before.pop(("config",))
        self.assertEqual(code, now.pop(("config",))[0])
        self.assertEqual(code, common.EXIT_CLEAN)
        self.assertIn('"script_version": "0.4.0"', printed)
        self.assertEqual(before, now)
        self.assertEqual(now[("check", "pinned-versions")][0], common.EXIT_FINDINGS)


class Survey(Case):
    def test_rows_licenses_and_uncovered_ecosystems(self):
        self.write("src/App/App.csproj", project('<PackageReference Include="Foo" Version="1.2.3" />',
                                                 '<PackageReference Include="Bar" Version="2.*" />'))
        self.write("web/package.json", "{}")
        cache = self.root / "cache"
        nuspec = '<package><metadata><license type="expression">MIT</license></metadata></package>'
        (cache / "foo" / "1.2.3").mkdir(parents=True)
        (cache / "foo" / "1.2.3" / "foo.nuspec").write_text(nuspec, encoding="utf-8")
        code, out = self.run_cli("survey", "--packages-dir", str(cache))
        self.assertEqual(code, common.EXIT_CLEAN)
        self.assertLess(out.index("## Not covered"), out.index("## Direct dependencies"))
        self.assertIn("npm dependencies declared in `web/package.json`", out)
        self.assertIn('name: "Foo", version: "1.2.3", form: plain', out)
        self.assertIn('license: "MIT"', out)
        self.assertIn('license: "not read (version not fixed)"', out)
        self.assertIn("survey: {commit:", out)
        for word in ("severity", "finding", "SEC-S"):
            self.assertNotIn(word, out)


if __name__ == "__main__":
    unittest.main()
