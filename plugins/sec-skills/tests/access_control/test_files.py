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
        self.assertEqual(self.names(), ["src/A.cs", "src/C.cs"])
        with tempfile.TemporaryDirectory() as outside:
            (self.root / "docs").symlink_to(outside)
            self.assertEqual(self.names(), ["src/A.cs", "src/C.cs"])
            (Path(outside) / "D.cs").write_text("x")
            with self.assertRaisesRegex(NotRun, "docs is a symbolic link"):
                self.names()
            (self.root / "docs").rename(self.root / "node_modules")
            self.assertEqual(self.names(), ["src/A.cs", "src/C.cs"])

    def test_a_submodule_is_read_and_another_checkout_is_not(self):
        for folder in (self.root, self.root / "sub", self.root / "other"):
            self.write(f"{folder.name if folder != self.root else '.'}/A.cs")
            for command in (["init", "-q"], ["add", "A.cs"], ["-c", "user.name=a", "-c", "user.email=a@example.com", "commit", "-qm", "a"]):
                subprocess.run(["git", "-C", str(folder), *command], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "sub"], check=True, capture_output=True)
        self.assertEqual(self.names(), ["A.cs", "sub/A.cs"])

    def test_the_files_of_a_folder_come_before_its_subfolders(self):
        for name in ("src/b/A.cs", "src/Z.cs", "src/a/B.cs"):
            self.write(name)
        self.assertEqual(self.names(), ["src/Z.cs", "src/a/B.cs", "src/b/A.cs"])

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
