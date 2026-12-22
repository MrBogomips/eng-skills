"""Which files the shared reader finds, and how it reads them."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401  (puts the scripts on the path)
import sec_common
from sec_common import NotRun


class FilesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, name: str, content: bytes = b"x") -> None:
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_bytes(content)

    def names(self) -> list:
        return [name for name, _ in sec_common.walk(self.root, (".cs",))]

    def test_in_a_checkout_what_git_ignores_is_left_out_and_no_name_is(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.write(".gitignore", b"obj/\n")
        for name in ("src/A.cs", "src/obj/B.cs", "src/venv/C.cs", "target/D.cs", ".hidden/E.cs"):
            self.write(name)
        self.assertEqual(self.names(), ["src/A.cs", "src/venv/C.cs", "target/D.cs"])

    def test_outside_a_checkout_build_folders_are_left_out(self):
        self.write("src/A.cs")
        self.write("src/node_modules/B.cs")
        self.assertEqual(self.names(), ["src/A.cs"])

    def test_a_link_is_not_followed_in_silence(self):
        self.write("src/A.cs")
        (self.root / "src/B.cs").symlink_to(self.root / "src/A.cs")
        self.assertEqual(self.names(), ["src/A.cs"])
        self.write("notes/C.txt")
        (self.root / "src/C.cs").symlink_to(self.root / "notes/C.txt")
        with self.assertRaisesRegex(NotRun, "src/C.cs is a symbolic link"):
            self.names()

    def test_the_encoding_is_the_one_the_first_bytes_declare(self):
        for encoding in ("utf-8", "utf-8-sig", "utf-16", "utf-32", "utf-16-le"):
            with self.subTest(encoding):
                self.write("A.cs", "class A\r\n{ }".encode(encoding))
                self.assertEqual(sec_common.read_source(self.root / "A.cs"), "class A\n{ }")

    def test_nothing_printed_is_a_command_for_a_ci_server(self):
        for text in ("##[error]x", "##vso[task.setvariable variable=a]b"):
            self.assertNotRegex(sec_common.one_line(text) + sec_common.yaml_text(text), r"##\w*\.?\w*\[")


if __name__ == "__main__":
    unittest.main()
