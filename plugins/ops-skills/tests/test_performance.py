"""Scenarios for performance.py: complete objectives, measurements on a small server, limits and comparisons."""

from __future__ import annotations

import copy
import itertools
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/performance-engineering/scripts/performance.py"
TEMPLATE = ROOT / "skills/performance-engineering/assets/performance-engineering.md"
MANIFEST = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
ENTRY = {"name": "list", "what": "a clerk opens the list", "percentile": 95, "limit_ms": 200, "load": "3 at once",
         "environment": "the test server", "paths": ["/list"], "at_once": 3, "rounds": 4, "at_least_bytes": 5}


class Shop(BaseHTTPRequestHandler):
    seen: list[str] = []

    def do_GET(self) -> None:
        Shop.seen.append(self.path)
        code = {"/broken": 500, "/moved": 302}.get(self.path, 200)
        self.send_response(code)
        if self.path == "/cut":
            self.send_header("Content-Length", "1000")
        if code == 302:
            self.send_header("Location", "/list")
        self.end_headers()
        self.wfile.write(b"" if self.path == "/empty" else b"twelve shelves")

    def log_message(self, *_) -> None:
        pass


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class Project(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = {"base_url": "http://localhost:1", "objectives": [copy.deepcopy(ENTRY)]}

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def samples(self, file: str, *runs: float, name: str = "list") -> None:
        self.write(file, "name,run,ms\n" + "".join(f"{name},{i},{ms}\n" for i, ms in enumerate(runs, 1)))

    def run_script(self, *arguments: str, trace_dir: str = "") -> subprocess.CompletedProcess:
        environment = {**os.environ, "HARNESS_TRACE_DIR": trace_dir, "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, str(SCRIPT), *arguments], cwd=self.root, env=environment,
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def expect(self, arguments: str, *findings: str, code: int | None = None) -> str:
        self.write(".ops-skills/performance-engineering.md", f"---\n{yaml.safe_dump(self.data, sort_keys=False)}---\n")
        run = self.run_script(*arguments.split())
        found = [f"{rule} {name}" for rule, name in re.findall(r"(?m)^- (OPS-\w+) \w+ \S+ \[(.+?)\]:", run.stdout)]
        self.assertEqual(sorted(findings), sorted(found), run.stdout + run.stderr)
        self.assertEqual((1 if findings else 0) if code is None else code, run.returncode, run.stdout + run.stderr)
        return run.stdout


class ObjectivesTest(Project):
    def test_complete(self) -> None:
        self.assertNotIn("notice", self.expect("objectives"))

    def test_what_is_missing_is_named(self) -> None:
        for key in ("what", "percentile", "limit_ms", "load", "environment"):
            with self.subTest(key=key):
                self.data["objectives"] = [{k: v for k, v in ENTRY.items() if k != key}]
                self.assertIn(f"does not give {key}", self.expect("objectives", "OPS-P2 objective.list"))

    def test_none(self) -> None:
        for listed in ([], None):
            self.data["objectives"] = listed
            self.expect("objectives", "OPS-P2 objectives")

    def test_a_path_needs_its_load(self) -> None:
        self.data["objectives"][0]["at_one"] = self.data["objectives"][0].pop("at_once")
        self.assertIn("does not give at_once", self.expect("objectives", "OPS-P2 objective.list"))
        self.expect("measure a.csv", code=2)

    def test_notices(self) -> None:
        del self.data["objectives"][0]["paths"]
        self.data["proposed"] = ["objectives.list"]
        out = self.expect("objectives")
        self.assertIn("another tool", out)
        self.assertIn("confirmed by nobody: objectives.list", out)

    def test_known(self) -> None:
        del self.data["objectives"][0]["load"]
        self.data["known"] = [{"rule": "OPS-P2", "name": "objective.list"}, {"rule": "OPS-P2", "name": "objective.gone"}]
        self.assertIn("objective.gone, which is no longer found", self.expect("objectives", "OPS-P2 objective.list", code=0))

    def test_not_run(self) -> None:
        for listed in ("fast", [{**ENTRY, "paths": ["/a", 5]}], [{**ENTRY, "paths": ["/a b"]}], [{"what": "x"}], [ENTRY, ENTRY]):
            with self.subTest(listed=listed):
                self.data["objectives"] = listed
                self.expect("objectives", code=2)


class MeasureTest(Project):
    def setUp(self) -> None:
        super().setUp()
        server = ThreadingHTTPServer(("127.0.0.1", 0), Shop)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.data["base_url"] = f"http://127.0.0.1:{server.server_address[1]}"
        Shop.seen.clear()

    def test_runs_are_added(self) -> None:
        self.assertIn("3 at once, 4 rounds, 1 of 1 paths", self.expect("measure perf/a.csv --runs 2"))
        self.assertIn("is there already", self.expect("measure perf/a.csv --runs 1", code=2))
        self.expect("measure perf/a.csv --runs 1 --add")
        rows = (self.root / "perf/a.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual("name,run,ms", rows[0])
        self.assertEqual(["1"] * 12 + ["2"] * 12 + ["3"] * 12, [row.split(",")[1] for row in rows[1:]])
        self.assertEqual(3 * 3 * 5, len(Shop.seen))  # one round of each run is not counted

    def test_paths_in_turn(self) -> None:
        self.data["objectives"][0].update(paths=["/list", "/other"], at_once=1, rounds=3)
        self.expect("measure a.csv --runs 1")
        self.assertEqual(["/list", "/other"] * 2, Shop.seen)

    def test_a_wrong_answer_is_not_run(self) -> None:
        for path in ("/broken", "/moved", "/empty", "/cut"):
            with self.subTest(path=path):
                self.data["objectives"][0]["paths"] = [path]
                self.assertIn(path, self.expect("measure a.csv", code=2))
        self.assertFalse((self.root / "a.csv").exists())

    def test_a_file_of_another_tool_is_left_alone(self) -> None:
        for text in ("name,run,ms\nlist,1,100", "run,name,ms\n1,list,100\n"):
            with self.subTest(text=text):
                self.write("a.csv", text)
                self.expect("measure a.csv --add", code=2)
                self.assertEqual(text, (self.root / "a.csv").read_text(encoding="utf-8"))
        self.assertEqual([], Shop.seen)

    def test_another_machine_is_refused(self) -> None:
        for url in ("http://shop.example.org", "http://localhost.example.org", "http://localhost@shop.example.org", "file:///x",
                    "http://localhost/#", "http://localhost/?a="):
            with self.subTest(url=url):
                self.data["base_url"] = url
                self.expect("measure a.csv", code=2)

    def test_only_one_and_the_others(self) -> None:
        self.data["objectives"] += [{**ENTRY, "name": "job", "paths": []}, {**ENTRY, "name": "other", "paths": ["/other"]}]
        self.assertIn("job was not measured", self.expect("measure a.csv --runs 1"))
        self.expect("measure b.csv --runs 1 --only other")
        self.assertNotIn("list", (self.root / "b.csv").read_text(encoding="utf-8"))
        self.expect("measure b.csv --only gone", code=2)
        self.expect("measure b.csv --only job", code=2)


class LimitsTest(Project):
    def test_within(self) -> None:
        self.samples("a.csv", 100, 110, 120, 130, 210)
        out = self.expect("limits a.csv")
        self.assertIn("120 ms (100 to 210, 5 runs), limit 200 ms: some runs are over it", out)

    def test_over(self) -> None:
        self.samples("a.csv", 100, 210, 220, 230, 240)
        self.expect("limits a.csv", "OPS-P6 limit.list")

    def test_the_percentile_of_each_run(self) -> None:
        self.write("a.csv", "name,run,ms\n" + "".join(f"list,{run},{900 if i > 17 else 10}\n" for run in range(5) for i in range(20)))
        self.expect("limits a.csv", "OPS-P6 limit.list")  # 2 of 20 are slow: more than 5 of 100

    def test_a_percentile_with_a_fraction(self) -> None:
        self.data["objectives"][0]["percentile"] = 99.9
        self.write("a.csv", "name,run,ms\n" + "".join(f"list,{run},{10 if i else 900}\n" for run in range(5) for i in range(1000)))
        self.expect("limits a.csv")

    def test_just_over_shows_why(self) -> None:
        self.samples("a.csv", *[200.3] * 5)
        self.assertIn("200.3 ms", self.expect("limits a.csv", "OPS-P6 limit.list"))

    def test_too_few_runs(self) -> None:
        self.samples("a.csv", 100, 100, 100, 100)
        self.expect("limits a.csv", code=2)

    def test_what_is_not_judged_does_not_pass(self) -> None:
        self.data["objectives"].append({**ENTRY, "name": "job"})
        self.samples("a.csv", *[100] * 5)
        self.assertIn("job was not judged", self.expect("limits a.csv", code=2))
        self.expect("limits a.csv --only list")
        self.samples("a.csv", *[300] * 5)
        self.assertIn("job was not judged", self.expect("limits a.csv", "OPS-P6 limit.list"))

    def test_a_short_run_is_told(self) -> None:
        self.samples("a.csv", *[100] * 5)
        self.assertIn("a run of 1 request(s) is too short", self.expect("limits a.csv"))

    def test_known_needs_a_decision(self) -> None:
        self.samples("a.csv", *[300] * 5)
        self.data["known"] = [{"rule": "OPS-P6", "name": "limit.list"}]
        self.assertIn("only an accepted decision", self.expect("limits a.csv", "OPS-P6 limit.list"))
        self.data["known"][0]["decision"] = "0012"
        self.expect("limits a.csv", "OPS-P6 limit.list", code=0)

    def test_not_run(self) -> None:
        for text in ("", "a,b\n1,2\n", "name,run,ms\nlist,1,fast\n", "name,run,ms\nlist,1\n", "name,run,ms\nlist,1,nan\n",
                     "name,run,ms\nlist,1,812,5\n"):
            with self.subTest(text=text):
                self.write("a.csv", text)
                self.expect("limits a.csv", code=2)
        self.expect("limits gone.csv", code=2)


class CompareTest(Project):
    def compare(self, before: list[float], after: list[float], *findings: str, code: int | None = None) -> str:
        self.samples("a.csv", *before)
        self.samples("b.csv", *after)
        return self.expect("compare a.csv b.csv", *findings, code=code)

    def test_slower(self) -> None:
        self.compare([100, 102, 98, 101, 99], [120, 121, 119, 125, 130], "OPS-P6 slower.list")

    def test_faster(self) -> None:
        self.assertIn(": faster", self.compare([120, 121, 119, 125, 130], [100, 102, 98, 101, 99]))

    def test_noise(self) -> None:
        out = self.compare([214, 247, 206, 221, 198, 259, 203, 232, 209, 211], [238, 220, 205, 215, 241])
        self.assertIn("no difference shown", out)
        self.assertIn("10 runs", out)

    def test_one_slow_run_does_not_hide_a_difference(self) -> None:
        self.assertIn(": faster", self.compare([*range(100, 110)], [*range(50, 59), 900]))

    def test_a_small_slowdown_does_not_fail(self) -> None:
        self.assertIn("slower, by less than 5%", self.compare([100, 100.1, 100.2, 100.3, 100.4], [102, 102.1, 102.2, 102.3, 102.4]))

    def test_the_order_decides_not_the_medians(self) -> None:
        before, after = [10] * 11 + [100] * 12, [99.9] * 12 + [300] * 11
        self.compare(before, after, "OPS-P6 slower.list")

    def test_too_many_runs(self) -> None:
        self.assertIn("5 to 60", self.compare([100] * 61, [100] * 61, code=2))

    def test_equal_runs(self) -> None:
        self.assertIn("no difference", self.compare([100] * 5, [100] * 5))

    def test_one_run_is_no_comparison(self) -> None:
        self.assertIn("10 runs before and 1 after", self.compare([200] * 10, [238], code=2))

    def test_a_name_that_is_no_objective(self) -> None:
        for file in ("a.csv", "b.csv"):
            self.samples(file, 1, 2, 3, 4, 5, name="total")
        self.assertIn("total, percentile 50", self.expect("compare a.csv b.csv"))


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class ChanceTest(unittest.TestCase):
    def test_against_every_order(self) -> None:
        spec = importlib.util.spec_from_file_location("performance", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules["performance"] = module
        spec.loader.exec_module(module)
        for before, after in (([1, 2, 3, 4, 5], [6, 7, 8, 9, 10]), ([1, 3, 5, 7], [2, 4, 6, 8, 9]), ([9, 8, 1], [2, 3, 4, 5])):
            values, n, m = before + after, len(before), len(after)
            wins = [sum(values[b] < values[a] for b in pick for a in range(n + m) if a not in pick)
                    for pick in itertools.combinations(range(n + m), n)]
            seen = min(wins[0], n * m - wins[0])
            expected = min(1, 2 * sum(w <= seen for w in wins) / len(wins))
            self.assertAlmostEqual(expected, module.chance(before, after))


class ScriptTest(Project):
    def test_wrong_files(self) -> None:
        self.assertEqual(2, self.run_script("compare", "a.csv").returncode)
        self.assertIn("not_run: [limits]", self.run_script("limits", "a.csv").stdout)

    def test_the_template_is_complete(self) -> None:
        self.data = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8").split("---\n")[1])
        self.assertIn("confirmed by nobody: objectives.route-of-the-day", self.expect("objectives"))

    def test_trace_and_constants(self) -> None:
        traces = self.root / "traces"
        self.run_script("objectives", trace_dir=str(traces))
        event = json.loads((traces / "ops-skills.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((MANIFEST["name"], MANIFEST["version"], "performance-engineering", "not_run"),
                         (event["plugin"], event["version"], event["skill"], event["outcome"]))
        self.assertTrue((ROOT / event["script"]).is_file())


if __name__ == "__main__":
    unittest.main()
