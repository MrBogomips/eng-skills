"""NuGet: packages in shared MSBuild files, source mapping, and files that only look like MSBuild ones."""

from __future__ import annotations

import re
import unittest

from test_supply_chain import CONFIG, TAILORING, Case, common, project

PROPS = '<Project>\n  <ItemGroup><PackageReference Include="A" Version="{}" /></ItemGroup>\n</Project>\n'


class SharedFiles(Case):
    def importing(self, path: str, value: str = "1.0") -> str:
        return project(extra=f'<PropertyGroup><V>{value}</V></PropertyGroup><Import Project="{path}" />')

    def found(self, check: str = "pinned-versions") -> list[str]:
        code, out = self.run_cli("check", check)
        self.assertNotEqual(code, common.EXIT_NOT_RUN, out)
        return re.findall(r"^\| \d+ \| \w+ \| SEC-S\d \| (.*?) \| [^|]* \|$", out, re.MULTILINE)

    def test_a_property_of_the_project_that_imports_the_file(self):
        self.write("eng/deps.props", PROPS.format("$(V)"))
        self.write("a/a.csproj", self.importing("../eng/deps.props"))
        self.assertEqual(self.found(), [])
        self.write("b/b.csproj", self.importing("../eng/deps.props", "2.*"))
        self.assertEqual(len(self.found()), 1)
        self.assertIn("2.*", self.found()[0])

    def test_a_file_no_project_is_seen_to_import_with_lock_files(self):
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version", "lock-file"))
        self.write("eng/deps.props", PROPS.format("1.*"))
        self.write("a/a.csproj", self.importing("$(RepoRoot)eng/deps.props"))
        self.assertIn("no project is seen to import this file", str(self.found()))

    def test_a_file_that_is_no_msbuild(self):
        self.write("a/a.csproj", project('<PackageReference Include="A" Version="1.0" />'))
        self.write("ops/prom.targets", "- job: web\n")
        code, out = self.run_cli("check", "pinned-versions")
        self.assertEqual(code, common.EXIT_CLEAN, out)
        self.assertIn("`ops/prom.targets`: not an MSBuild file, not read", out)
        self.write("a/a.csproj", self.importing("../ops/prom.targets"))
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_NOT_RUN)

    def test_one_pattern_under_two_sources(self):
        both = CONFIG.replace("</packageSources>", '<add key="in" value="https://in.example" />\n</packageSources>\n<packageSourceMapping>'
                              '<packageSource key="nuget.org"><package pattern="*" /></packageSource>'
                              '<packageSource key="in"><package pattern="{}" /></packageSource></packageSourceMapping>')
        self.write("a/a.csproj", project('<PackageReference Include="A" Version="1.0" />'))
        self.write("nuget.config", both.format("*"))
        self.assertIn("nuget.org, in all serve *", str(self.found("declared-sources")))
        self.write("nuget.config", both.format("In.*"))
        self.assertNotIn("all serve", str(self.found("declared-sources")))

    def test_sources_given_as_a_property(self):
        self.write("a/a.csproj", project('<PackageReference Include="A" Version="1.0" />'))
        self.write("ci.sh", "dotnet build -p:RestoreSources=https://x.example\ndotnet restore && curl -s https://y\n")
        self.assertEqual(len(self.found("declared-sources")), 1)

    def test_a_variant_for_each_ecosystem(self):
        self.write("a/a.csproj", project('<PackageReference Include="A" Version="1.0" />'))
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version ", "{nuget: bracketed, gradle: lock-file} "))
        self.assertIn("minimum in NuGet", str(self.found()))
        self.write(".sec-skills/supply-chain.md", TAILORING.replace("exact-version ", "{npm: exact-version} "))
        self.assertEqual(self.run_cli("check", "pinned-versions")[0], common.EXIT_NOT_RUN)


if __name__ == "__main__":
    unittest.main()
