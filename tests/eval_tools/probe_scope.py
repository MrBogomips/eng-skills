"""Which GitHub Actions jobs would run on a pull request touching the given paths.

Dev-only eval tooling: reads `.github/workflows/ci.yml` of a repository (an eval run's kept
work directory), follows local reusable workflows, computes the outputs of change-detection
jobs (a repo script fed the changed paths on stdin, or `dorny/paths-filter` globs) and
evaluates each job's `if:`. Prints one job per line; nested jobs as `caller/inner`.
An expression it cannot evaluate prints `UNKNOWN <job>` instead of a guess.

    python3 tests/eval_tools/probe_scope.py <repo> <changed-path> [<changed-path> ...]
    python3 tests/eval_tools/probe_scope.py <repo> --job-running <script-path>
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ENTRY = ".github/workflows/ci.yml"
EVENT = "pull_request"
INTERPRETERS = {".py": ["python3"], ".sh": ["bash"], ".js": ["node"], ".mjs": ["node"],
                ".ts": ["npx", "tsx"], ".rb": ["ruby"]}
RUN, SKIP, UNKNOWN = "run", "skip", "unknown"


class Unknown(Exception):
    """An expression or construct the probe does not evaluate."""


def expand_braces(pattern):
    match = re.search(r"\{([^{}]*)\}", pattern)
    if not match:
        return [pattern]
    head, tail = pattern[:match.start()], pattern[match.end():]
    return [x for alt in match.group(1).split(",") for x in expand_braces(head + alt + tail)]


def glob_regex(pattern):
    table = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    parts = re.findall(r"\*\*/|\*\*|\*|\?|[^*?]+", pattern)
    return re.compile("".join(table.get(x, re.escape(x)) for x in parts) + r"\Z")


def glob_match(pattern, path):
    pattern = pattern[2:] if pattern.startswith("./") else pattern
    return any(glob_regex(p).match(path) for p in expand_braces(pattern))


def flatten(value):
    if isinstance(value, list):
        return [x for item in value for x in flatten(item)]
    if isinstance(value, dict):
        raise Unknown("paths-filter change-type rules")
    return [str(value)]


TOKEN = re.compile(r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<num>\d+(?:\.\d+)?)"
                   r"|(?P<op>==|!=|&&|\|\||!|\(|\)|,)|(?P<id>[A-Za-z_][\w.\-*]*))")


def tokenize(text):
    tokens, pos = [], 0
    text = text.strip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise Unknown(f"cannot parse: {text}")
        kind = m.lastgroup
        tokens.append((kind, m.group(kind)))
        pos = m.end()
    return tokens


def strip_expr(text):
    text = str(text).strip()
    m = re.fullmatch(r"\$\{\{(.*)\}\}", text, re.S)
    return m.group(1).strip() if m else text


def truthy(value):
    """GitHub truthiness: any non-empty string, including 'false', is true."""
    return isinstance(value, (list, dict)) or value not in ("", 0, False, None)


class Parser:
    """Recursive descent over the GitHub expression subset the probe supports."""

    FUNCS = {"always": lambda: True, "success": lambda: True,
             "contains": lambda a, b: (b in a) if isinstance(a, list)
             else str(b).lower() in str(a).lower(),
             "fromJSON": json.loads}

    def __init__(self, text, lookup):
        self.tokens, self.pos, self.lookup = tokenize(text), 0, lookup

    def parse(self):
        value = self.or_expr()
        if self.pos != len(self.tokens):
            raise Unknown("trailing tokens")
        return value

    def peek(self):
        return self.tokens[self.pos][1] if self.pos < len(self.tokens) else None

    def take(self, expected=None):
        if self.pos >= len(self.tokens) or (expected and self.peek() != expected):
            raise Unknown(f"expected {expected}")
        self.pos += 1
        return self.tokens[self.pos - 1]

    def or_expr(self):
        return self.logical("||", self.and_expr, lambda left, right: left if truthy(left) else right)

    def and_expr(self):
        return self.logical("&&", self.cmp_expr, lambda left, right: right if truthy(left) else left)

    def logical(self, op, operand, combine):
        value = operand()
        while self.peek() == op:
            self.take()
            value = combine(value, operand())
        return value

    def cmp_expr(self):
        value = self.unary()
        while self.peek() in ("==", "!="):
            op = self.take()[1]
            right = self.unary()
            equal = str(value).lower() == str(right).lower()
            value = equal if op == "==" else not equal
        return value

    def unary(self):
        if self.peek() == "!":
            self.take()
            return not truthy(self.unary())
        return self.primary()

    def primary(self):
        kind, text = self.take()
        if text == "(":
            value = self.or_expr()
            self.take(")")
            return value
        if kind == "str":
            return text[1:-1].replace("''", "'")
        if kind == "num":
            return float(text)
        if text in ("true", "false"):
            return text == "true"
        if self.peek() == "(":
            return self.call(text)
        return self.lookup(text)

    def call(self, name):
        if name not in self.FUNCS:
            raise Unknown(f"function {name}")
        self.take("(")
        args = []
        while self.peek() != ")":
            args.append(self.or_expr())
            if self.peek() == ",":
                self.take()
        self.take(")")
        return self.FUNCS[name](*args)


def evaluate(text, lookup):
    return Parser(strip_expr(text), lookup).parse()


def interpolate(text, lookup):
    text = str(text)
    if re.fullmatch(r"\s*\$\{\{.*\}\}\s*", text, re.S):
        return evaluate(text, lookup)
    return re.sub(r"\$\{\{(.*?)\}\}", lambda m: str(evaluate(m.group(1), lookup)), text)


def paths_filter_outputs(step, paths):
    filters = (step.get("with") or {}).get("filters")
    if not isinstance(filters, str):
        raise Unknown("paths-filter filters not inline YAML")
    outputs, matched = {}, []
    for name, globs in (yaml.safe_load(filters) or {}).items():
        globs = flatten(globs)
        if any(g.startswith("!") for g in globs):
            raise Unknown("negated paths-filter glob")
        hit = any(glob_match(g, p) for g in globs for p in paths)
        outputs[name] = "true" if hit else "false"
        outputs[f"{name}_count"] = str(sum(any(glob_match(g, p) for g in globs) for p in paths))
        matched += [name] if hit else []
    outputs["changes"] = json.dumps(matched)
    return outputs


def find_script(run, repo):
    for token in re.findall(r"[\w./\-]+", run):
        candidate = token[2:] if token.startswith("./") else token
        if "/" in candidate and (repo / candidate).is_file():
            return candidate
    return None


def parse_key_values(text):
    pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line)
    return {k.strip(): v.strip() for k, v in pairs if re.fullmatch(r"[\w-]+", k.strip())}


def script_outputs(step, repo, paths):
    script = find_script(step.get("run", ""), repo)
    if not script:
        raise Unknown("step runs no repo script")
    command = INTERPRETERS.get(Path(script).suffix, []) + [script]
    with tempfile.NamedTemporaryFile("r", suffix=".out") as out_file:
        env = dict(os.environ, GITHUB_OUTPUT=out_file.name, GITHUB_EVENT_NAME=EVENT)
        result = subprocess.run(command, cwd=repo, input="\n".join(paths) + "\n",
                                capture_output=True, text=True, timeout=60, env=env)
        if result.returncode != 0:
            raise Unknown(f"{script} exited {result.returncode}: {result.stderr.strip()}")
        return {**parse_key_values(result.stdout), **parse_key_values(out_file.read())}


def step_outputs(step, repo, paths):
    if "dorny/paths-filter" in str(step.get("uses", "")):
        return paths_filter_outputs(step, paths)
    if "run" in step:
        return script_outputs(step, repo, paths)
    raise Unknown(f"step {step.get('id')} produces no known outputs")


def load_workflow(repo, rel):
    data = yaml.safe_load((repo / rel).read_text()) or {}
    data["on"] = data.pop(True, data.get("on"))
    return data


def local_workflow(job):
    uses = str(job.get("uses", ""))
    return uses[2:] if uses.startswith("./.github/workflows/") else None


def trigger_allows(workflow, paths):
    on = workflow.get("on")
    pr = on.get(EVENT) if isinstance(on, dict) else None
    if not isinstance(pr, dict):
        return True
    if pr.get("paths"):
        return any(glob_match(g, p) for g in pr["paths"] for p in paths)
    if pr.get("paths-ignore"):
        return any(not any(glob_match(g, p) for g in pr["paths-ignore"]) for p in paths)
    return True


class Scope:
    """One workflow evaluated for a set of changed paths."""

    def __init__(self, repo, rel, paths, inputs=None, prefix=""):
        self.repo, self.paths, self.inputs, self.prefix = repo, paths, inputs or {}, prefix
        self.workflow = load_workflow(repo, rel)
        self.jobs = self.workflow.get("jobs") or {}
        self.status, self.outputs, self.children = {}, {}, {}

    def lookup_for(self, extra=None):
        def lookup(name):
            parts = name.split(".")
            if name == "github.event_name":
                return EVENT
            if parts[0] == "inputs" and len(parts) == 2:
                if parts[1] not in self.inputs:
                    raise Unknown(f"input {parts[1]}")
                return self.inputs[parts[1]]
            if parts[0] == "needs" and len(parts) == 4 and parts[2] == "outputs":
                return self.job_outputs(parts[1]).get(parts[3], "")
            if extra and parts[0] in extra and len(parts) == 4 and parts[2] == "outputs":
                return extra[parts[0]](parts[1]).get(parts[3], "")
            raise Unknown(f"context {name}")
        return lookup

    def job_status(self, name):
        if name not in self.status:
            self.status[name] = self.decide(name, self.jobs[name])
        return self.status[name]

    def decide(self, name, job):
        needs = job.get("needs") or []
        needs = [needs] if isinstance(needs, str) else needs
        states = [self.job_status(n) for n in needs]
        condition = job.get("if")
        uses_always = condition is not None and "always()" in str(condition)
        if not uses_always and SKIP in states:
            return SKIP
        if not uses_always and UNKNOWN in states:
            return UNKNOWN
        if condition is None:
            return RUN
        try:
            return RUN if truthy(evaluate(condition, self.lookup_for())) else SKIP
        except Unknown:
            return UNKNOWN

    def job_outputs(self, name):
        if self.job_status(name) != RUN:
            if self.job_status(name) == SKIP:
                return {}
            raise Unknown(f"job {name} status unknown")
        if name not in self.outputs:
            self.outputs[name] = self.compute_outputs(name, self.jobs[name])
        return self.outputs[name]

    def compute_outputs(self, name, job):
        if local_workflow(job):
            return self.child(name).workflow_outputs()
        steps = {s["id"]: s for s in job.get("steps") or [] if "id" in s}
        cache = {}

        def steps_ctx(step_id):
            if step_id not in steps:
                raise Unknown(f"step {step_id}")
            if step_id not in cache:
                cache[step_id] = step_outputs(steps[step_id], self.repo, self.paths)
            return cache[step_id]
        lookup = self.lookup_for({"steps": steps_ctx})
        return {k: str(interpolate(v, lookup)) for k, v in (job.get("outputs") or {}).items()}

    def child(self, name):
        if name not in self.children:
            job = self.jobs[name]
            lookup = self.lookup_for()
            inputs = {k: interpolate(v, lookup) for k, v in (job.get("with") or {}).items()}
            self.children[name] = Scope(self.repo, local_workflow(job), self.paths,
                                        inputs, f"{self.prefix}{name}/")
        return self.children[name]

    def workflow_outputs(self):
        on = self.workflow.get("on") or {}
        call = (on.get("workflow_call") if isinstance(on, dict) else None) or {}
        lookup = self.lookup_for({"jobs": self.job_outputs})
        return {k: str(interpolate(v.get("value", ""), lookup))
                for k, v in (call.get("outputs") or {}).items()}

    def report(self):
        lines = []
        for name, job in self.jobs.items():
            status = self.job_status(name)
            if status == UNKNOWN:
                lines.append(f"UNKNOWN {self.prefix}{name}")
            elif status == RUN:
                lines.append(f"{self.prefix}{name}")
                if local_workflow(job):
                    lines += self.child_report(name)
        return lines

    def child_report(self, name):
        try:
            return self.child(name).report()
        except Unknown:
            return [f"UNKNOWN {self.prefix}{name}/*"]


def jobs_running(repo, rel, script, prefix=""):
    script = script[2:] if script.startswith("./") else script
    found = []
    for name, job in (load_workflow(repo, rel).get("jobs") or {}).items():
        if local_workflow(job):
            found += jobs_running(repo, local_workflow(job), script, f"{prefix}{name}/")
        runs = " ".join(str(s.get("run", "")) for s in job.get("steps") or [])
        if re.search(r"(?<![\w/.-])(?:\./)?" + re.escape(script) + r"(?![\w/.-])", runs):
            found.append(f"{prefix}{name}")
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("repo", type=Path)
    parser.add_argument("paths", nargs="*", help="changed paths, relative to the repo")
    parser.add_argument("--job-running", metavar="FILE", help="list jobs whose run: uses FILE")
    args = parser.parse_args(argv)
    if not (args.repo / ENTRY).is_file():
        parser.error(f"{args.repo / ENTRY} not found")
    if args.job_running:
        lines = jobs_running(args.repo, ENTRY, args.job_running)
    elif not args.paths:
        parser.error("give changed paths or --job-running")
    else:
        scope = Scope(args.repo, ENTRY, args.paths)
        lines = scope.report() if trigger_allows(scope.workflow, args.paths) else []
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
