"""The skipped-tests check of test-strategy: what it finds, what it counts, and when it says it did not run."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "test-strategy" / "scripts" / "skipped_tests.py"
KILN = ROOT / "evals" / "shared" / "kiln" / "main"
TODAY = "2026-12-23"


class SkippedTestsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_script(self, *args, root=None):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root or self.root), "--today", TODAY, *args],
                              capture_output=True, text=True)

    def outcome(self, name, text):
        """(exit status, reasons found) for one file."""
        self.write(name, text)
        result = self.run_script()
        reasons = [line.split(": ", 2)[2] for line in result.stdout.splitlines() if ": TST-S7 low: " in line]
        return result.returncode, reasons

    def test_csharp_skips(self):
        cases = {
            '[Fact(Skip = "price list. Until 2027-01-31")]': (0, None),
            '[Fact(Skip = "price list")]': (1, "no date"),
            '[Fact(Skip = "")]': (1, "no reason and no date"),
            '[Fact(Skip = "Until 2027-01-31")]': (1, "no reason"),
            '[Fact(Skip = "price list. Until 2026-12-22")]': (1, "past its date, 2026-12-22"),
            '[Fact(Skip = "price list. Until 2026-12-23")]': (0, None),
            '[Fact(Skip = "price list. Until 2027-02-31")]': (1, "no date"),
            '[Theory(DisplayName = "a", Skip = "x (y). Until 2027-01-31")]': (0, None),
            '[Test, Ignore("price list")]': (1, "no date"),
            '[TestMethod]\n    [Ignore]': (1, "no reason and no date"),
            '[Fact(Skip = @"price ""list"". Until 2027-01-31")]': (0, None),
        }
        for attribute, (status, reason) in cases.items():
            with self.subTest(attribute=attribute):
                found = self.outcome("ATests.cs", f"class A {{\n    {attribute}\n    public void B() {{ }}\n}}\n")
                self.assertEqual(found[0], status, found)
                self.assertEqual(len(found[1]), 0 if reason is None else 1)
                if reason:
                    self.assertTrue(found[1][0].startswith(reason), found)

    def test_java_skips(self):
        cases = {
            '@Disabled("board. Until 2027-01-31")': (0, None),
            "@Disabled": (1, "no reason and no date"),
            "@Disabled()": (1, "no reason and no date"),
            '@Disabled(value = "board")': (1, "no date"),
            '@Ignore("board. Until 2026-10-15")': (1, "past its date, 2026-10-15"),
            '@Disabled("board. "\n        + "Until 2027-01-31")': (0, None),
            '@DisabledOnOs(OS.WINDOWS)': (0, None),
        }
        for annotation, (status, reason) in cases.items():
            with self.subTest(annotation=annotation):
                found = self.outcome("ATest.java", f"class A {{\n    {annotation}\n    @Test\n    void b() {{}}\n}}\n")
                self.assertEqual(found[0], status, found)
                self.assertEqual(len(found[1]), 0 if reason is None else 1)
                if reason:
                    self.assertTrue(found[1][0].startswith(reason), found)

    def test_comments_and_strings_are_not_skips(self):
        status, reasons = self.outcome("ATests.cs", '''class A {
    // [Fact(Skip = "old")]
    /* [Ignore] */
    [Fact] public void B() { var s = "[Fact(Skip = \\"x\\")]"; var q = '"'; var r = """ [Ignore] """; }
}
''')
        self.assertEqual((status, reasons), (0, []))

    def test_a_reason_that_is_not_a_text_is_a_notice_not_a_finding(self):
        self.write("ATests.cs", "class A {\n    [Fact(Skip = Reasons.Later)]\n    public void B() { }\n}\n")
        result = self.run_script()
        self.assertEqual(result.returncode, 0)
        self.assertIn("notice: ATests.cs:2: the reason is not a text here: not verified", result.stdout)

    def test_code_with_the_same_names_is_not_a_skip(self):
        self.write("ATests.cs", """class A {
    [Fact]
    public void B() {
        var page = new Page { Take = 10, Skip = 20 }; Load(new Page(Skip = 5)); options.Skip = "x";
        model.Entity<C>().Ignore(x => x.D); builder.Ignore("D"); int[] a = [Ignore(3), Fact(2)];
    }
}
""")
        result = self.run_script("--count")
        self.assertIn("| ATests.cs | 1 | 0 |", result.stdout)
        self.assertNotIn("notice", result.stdout)

    def test_place_and_closing_block(self):
        self.write("tests/ATests.cs", 'class A {\n\n    [Fact(Skip = "later")]\n    public void B() { }\n}\n')
        out = self.run_script().stdout
        self.assertIn("tests/ATests.cs:3: TST-S7 low: no date", out)
        self.assertIn('  - {n: 1, source: check, severity: low, rule: TST-S7, where: "tests/ATests.cs:3", waived_by: null}', out)
        self.assertIn("verdict: {high: 0, medium: 0, low: 1}\nnot_run: []", out)

    def test_build_output_is_not_read(self):
        self.write("ATests.cs", "class A { [Fact] public void B() { } }")
        for folder in ("bin", "obj", "target", "build", "node_modules", ".git"):
            self.write(f"{folder}/BTests.cs", "class A { [Fact(Skip = \"\")] public void B() { } }")
        self.assertEqual(self.run_script().returncode, 0)

    def test_the_folders_left_out_are_named(self):
        self.write("src/build/ATests.cs", 'class A { [Fact(Skip = "x")] public void B() { } }')
        result = self.run_script()
        self.assertEqual(result.returncode, 2)
        self.assertIn("build", result.stdout)

    def test_not_run_without_tests_it_can_read(self):
        self.write("test_a.py", "def test_a(): pass")
        result = self.run_script()
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stdout.startswith("not run: no test in C# or Java"), result.stdout)
        self.assertIn("not_run: [skipped-tests]", result.stdout)

    def test_not_run_on_a_missing_folder(self):
        self.assertEqual(self.run_script(root=self.root / "none").returncode, 2)

    def test_count_describes_and_judges_nothing(self):
        result = self.run_script("--count", root=KILN)
        self.assertEqual(result.returncode, 0)
        self.assertIn("| tests/Kiln.Tests/ReserveHandlerTests.cs | 3 | 1 |", result.stdout)
        self.assertIn("| tests/Kiln.Tests/CloseFiringHandlerTests.cs | 2 | 1 |", result.stdout)
        self.assertIn("| notices/src/test/java/com/example/notices/NoticeSenderTest.java | 2 | 1 |", result.stdout)
        self.assertIn("| Total | 8 | 3 |", result.stdout)
        self.assertNotIn("TST-", result.stdout)
        self.assertNotIn("past", result.stdout)
        self.assertIn('tests/Kiln.Tests/ReserveHandlerTests.cs:35: "fails, look at it later"', result.stdout)

    def test_counts_every_kind_of_test(self):
        self.write("ATests.cs", "class A {\n [Fact, Trait(\"a\", \"b\")] void A() {}\n [Theory]\n [InlineData(1)] void B() {}\n"
                   " [Trait(\"a\", \"b\"), TestMethod] void C() {}\n [Xunit.Fact] void D() {}\n}")
        self.write("ATest.java", "class A {\n @Test void a() {}\n @ParameterizedTest void b() {}\n @TestFactory X c() {}\n"
                   " @TestMethodOrder(X.class) class I {}\n}")
        self.assertIn("| Total | 7 | 0 |", self.run_script("--count").stdout)

    def test_a_disabled_class_is_named(self):
        self.write("ATest.java", '@Disabled("board. Until 2027-01-31")\nclass A {\n @Test void a() {}\n @Test void b() {}\n}')
        self.assertIn("notice: ATest.java:1: a whole class is skipped", self.run_script("--count").stdout)


if __name__ == "__main__":
    unittest.main()
