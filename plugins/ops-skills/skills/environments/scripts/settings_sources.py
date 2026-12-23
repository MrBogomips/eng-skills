"""What a project's code reads as settings, and what its files give: the sources environments.py compares.

Reads C# and Java code; .env, JSON, YAML, properties, Compose, Kubernetes and Terraform files. It never prints. Copied
into projects together with environments.py.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run by environments.py
    yaml = None

SUFFIXES = {"dotnet": ".cs", "java": ".java"}
SKIPPED_DIRS = {"bin", "obj", "target", "build", "node_modules", ".git", ".gradle", ".terraform", "test", "tests"}
MARK = "\x00"  # stands in a value for the part a reference fills
EXTERNAL = "@external"
STORE_REFERENCE = re.compile(r"\s*(?:@external|\{\{.*\}\}|@Microsoft\.KeyVault\(.*\)|vault:.*|arn:aws:(?:secretsmanager|ssm):.*)\s*",
                             re.DOTALL)
RUNTIME_NAMES = re.compile(r"(?:random|java|sun)\.|os\.(?:name|arch|version)$|file\.(?:separator|encoding)$"
                           r"|(?:path|line)\.separator$|user\.(?:home|dir|name)$")


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input, dependency or covered stack."""


@dataclass(frozen=True)
class Read:
    """A setting the code reads. `names` has the others that may fill it, as in `${a:${b}}`."""
    names: tuple
    service: str
    where: str
    default: bool            # the code falls back on a value of its own
    only: str | None = None  # the one environment that reads it, for a placeholder in its file

    @property
    def name(self) -> str:
        return self.names[0]


@dataclass(frozen=True)
class Given:
    """A value a file gives to a setting."""
    name: str
    where: str
    residue: str                     # the value, with MARK where a reference without a default is
    needs: tuple = ()                # the names those references take their value from
    external: bool = False           # a reference to a secret store
    spring: bool = False             # its references are settings of the service, checked as reads
    owners: frozenset | None = None  # containers it is given to; None: any
    profile: str | None = None
    common: bool = False


@dataclass(frozen=True)
class Code:
    """What the code of one service says about its settings."""
    reads: list
    sections: list   # prefixes bound as a whole
    untyped: list    # prefixes bound to a type the source does not show
    branches: list   # (where, name of the environment)
    built: list      # places where the name of the setting is not a literal
    unknown: list    # (where, name) read from an object not recognised as the configuration


def read_text(path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise NotRun(f"{path}: cannot be read as UTF-8 text ({type(exc).__name__})") from exc


def yaml_error(exc: Exception) -> str:
    """Where a file is not valid. Never the parser's message, which can quote a value."""
    mark = getattr(exc, "problem_mark", None)
    return f"line {mark.line + 1}" if mark else type(exc).__name__


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


# ---------------------------------------------------------------- names

def loose(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def canonical(name: str, stack: str) -> str:
    """One form for the spellings a stack takes as the same setting: `Payments:ApiKey` and `Payments__ApiKey` in .NET,
    `payments.api-key` and `PAYMENTS_APIKEY` in Spring."""
    if stack == "dotnet":
        return re.sub(r"__|\.", ":", name.lower())
    return loose(name) if stack == "java" else name.lower()


def under(name: str, prefix: str, stack: str) -> bool:
    """Whether a setting belongs to a section, or to a list or map with that name."""
    if stack == "dotnet":
        return canonical(name, stack).startswith(canonical(prefix, stack) + ":")
    return any(canonical(name[:m.start()], stack) == canonical(prefix, stack) for m in re.finditer(r"[._:\[]", name))


def list_root(name: str, stack: str) -> str:
    """`Cors__Origins__0` belongs to `Cors__Origins`: lists of different lengths are not a gap."""
    if stack == "dotnet":  # one underscore is part of the name: `Address_1`
        return re.sub(r"(?:__|[.:])\d+(?:(?:__|[.:]).*)?$", "", name)
    return re.sub(r"(?:__|[._:]|\[)\d+(?:\W.*|_.*)?$", "", name)


# ---------------------------------------------------------------- values

def references(text: str, spring: bool) -> list[tuple[int, int, tuple, str | None]]:
    """(start, end, names, default) of each outer `${...}`; the default is None when there is none."""
    found, at = [], text.find("${")
    while at >= 0:
        depth, end = 0, at
        while end < len(text):
            if text.startswith("${", end):
                depth, end = depth + 1, end + 2
                continue
            if text[end] == "}":
                depth -= 1
                if not depth:
                    break
            end += 1
        else:
            break
        inner = text[at + 2:end]
        if spring:
            name, has, default = inner.partition(":")
            default = default if has else None
        else:
            match = re.match(r"(\w+)(?::?([-?+]))?(.*)", inner, re.DOTALL)
            name = match.group(1) if match else ""
            default = match.group(3) if match and match.group(2) in ("-", "+") else None
        if name.strip():
            nested = references(default, spring) if default else []
            whole = nested and nested[0][:2] == (0, len(default))
            chain = (name.strip(), *nested[0][2]) if whole else (name.strip(),)
            found.append((at, end + 1, chain, nested[0][3] if whole else default))
        at = text.find("${", end)
    return found


def given(name: str, where: str, value: str, spring: bool = False, **more) -> Given:
    value = re.sub(r"\$\((\w+)\)", r"${\1}", value)  # Kubernetes writes $(NAME)
    value = re.sub(r"\A\s*\$(\w+)\s*\Z|(?<=:)\$([A-Z_][A-Z0-9_]*)(?=@)", lambda m: f"${{{m.group(1) or m.group(2)}}}", value)
    if STORE_REFERENCE.fullmatch(value):
        return Given(name, where, "", external=True, **more)
    if re.fullmatch(r"\s*<[^<>]*>\s*", value):  # `<set by the operator>` is a note, not a value
        value = ""
    residue, needs, last = "", [], 0
    for start, end, chain, default in references(value, spring):
        residue += value[last:start] + (MARK if default is None else default)
        needs += [chain] if default is None else []
        last = end
    return Given(name, where, (residue + value[last:]).strip(), tuple(needs), spring=spring, **more)


# ---------------------------------------------------------------- files

def fields_of(node) -> dict:
    """The fields of a mapping, with those a merge key brings in."""
    if not isinstance(node, yaml.MappingNode):
        return {}
    merged, own = {}, {}
    for key, value in node.value:
        if not isinstance(key, yaml.ScalarNode):
            continue
        if key.value == "<<":
            for source in reversed(value.value if isinstance(value, yaml.SequenceNode) else [value]):
                merged.update(fields_of(source))
        else:
            own[key.value] = value
    return {**merged, **own}


def scalar(node) -> str:
    return "" if node.tag.endswith(":null") else node.value


def flatten(node, sep: str, prefix: str = "") -> list[tuple[str, int, str]]:
    """(name, line, value) of each scalar of a tree, and of the variables listed as `name` and `value`."""
    if isinstance(node, yaml.ScalarNode):
        return [(prefix[:-len(sep)], node.start_mark.line + 1, scalar(node))]
    if isinstance(node, yaml.SequenceNode):
        return [row for i, v in enumerate(node.value) for row in flatten(v, sep, f"{prefix}{i}{sep}")]
    fields = fields_of(node)
    if set(fields) & {"value", "valueFrom", "secretRef"} and isinstance(fields.get("name"), yaml.ScalarNode):
        value = fields.get("value")
        return [(fields["name"].value, node.start_mark.line + 1,
                 scalar(value) if isinstance(value, yaml.ScalarNode) else EXTERNAL)]
    return [row for k, v in fields.items() for row in flatten(v, sep, f"{prefix}{k}{sep}")]


def compose_rows(services) -> list[tuple]:
    rows = []
    for name, service in fields_of(services).items():
        block, owners = fields_of(service).get("environment"), frozenset({name})
        if isinstance(block, yaml.SequenceNode):
            for _, line, text in flatten(block, "."):
                key, has, value = text.partition("=")
                rows.append((key, line, value if has else f"${{{key}}}", owners))
        elif block is not None:  # a name with no value is passed on from the shell
            rows += [(k, v.start_mark.line + 1, scalar(v) or ("" if v.style else f"${{{k}}}"), owners)
                     for k, v in fields_of(block).items() if isinstance(v, yaml.ScalarNode)]
    return rows


def kubernetes_rows(tree) -> list[tuple]:
    fields = fields_of(tree)
    kind = fields["kind"].value if isinstance(fields.get("kind"), yaml.ScalarNode) else ""
    if isinstance(fields.get("items"), yaml.SequenceNode):
        return [row for item in fields["items"].value for row in kubernetes_rows(item)]
    if kind in ("ConfigMap", "Secret"):
        return [(*row, None) for key in ("data", "stringData") if key in fields for row in flatten(fields[key], ".")]
    owner, rows = fields_of(fields.get("metadata")).get("name"), []

    def walk(node) -> None:
        inner = fields_of(node)
        for key in ("containers", "initContainers"):
            for container in inner[key].value if isinstance(inner.get(key), yaml.SequenceNode) else []:
                parts = fields_of(container)
                owners = frozenset(n.value for n in (owner, parts.get("name")) if isinstance(n, yaml.ScalarNode))
                rows.extend((*row, owners) for row in (flatten(parts["env"], ".") if "env" in parts else []))
        for value in node.value if isinstance(node, yaml.SequenceNode) else inner.values():
            if not isinstance(value, yaml.ScalarNode):
                walk(value)

    walk(tree)
    return rows


def dotenv_rows(text: str) -> list[tuple]:
    rows = []
    for number, line in enumerate(text.split("\n"), 1):
        match = re.match(r"\s*(?:export\s+)?([\w.\-:]+)\s*=\s*(?:\"((?:\\.|[^\"\\])*)\"|'([^']*)'|(.*))", line)
        if match:
            quoted = match.group(2) if match.group(2) is not None else match.group(3)
            plain = re.sub(r"(?:^|\s)#.*$", "", match.group(4) or "").strip()
            rows.append((match.group(1), number, plain if quoted is None else quoted, None))
    return rows


def properties_documents(text: str) -> list[list[tuple]]:
    documents, lines, number = [[]], text.split("\n"), 0
    while number < len(lines):
        first, line = number, lines[number].strip()
        while re.search(r"(?<!\\)(?:\\\\)*\\$", line) and number + 1 < len(lines):
            number += 1
            line = line[:-1] + lines[number].strip()
        number += 1
        if re.fullmatch(r"[#!]---\s*", line):
            documents.append([])
        match = re.match(r"([^\s=:#!][^\s=:]*)\s*[=:\s]?\s*(.*)$", line)
        if match:
            documents[-1].append((match.group(1), first + 1, match.group(2), None))
    return documents


def documents_of(path: str, framework: bool) -> list[list[tuple]]:
    text, suffix = read_text(path), Path(path).suffix.lower()
    if suffix == ".properties":
        return properties_documents(text)
    if suffix not in (".json", ".yml", ".yaml"):
        return [dotenv_rows(text)]
    try:
        # JSON with comments, as .NET accepts it; tabs are not YAML.
        source = without_comments(text).replace("\t", "  ") if suffix == ".json" else text
        trees = [t for t in yaml.compose_all(source) if t is not None]
    except yaml.YAMLError as exc:
        raise NotRun(f"{path}: not valid {suffix[1:].upper()} ({yaml_error(exc)})") from exc
    documents = []
    for tree in trees:
        fields = {} if framework else fields_of(tree)
        if isinstance(fields.get("services"), yaml.MappingNode):
            documents.append(compose_rows(fields["services"]))
        elif "kind" in fields and "apiVersion" in fields:
            documents.append(kubernetes_rows(tree))
        else:
            documents.append([(*row, None) for row in flatten(tree, ":" if suffix == ".json" else ".")])
    return documents


def is_spring_file(path: str) -> bool:
    """Whether a file listed for a Java service has the form of Spring's own: no Compose, Kubernetes or .env file."""
    if Path(path).suffix.lower() not in (".yml", ".yaml"):
        return Path(path).suffix.lower() == ".properties"
    try:
        trees = [fields_of(t) for t in yaml.compose_all(read_text(path)) if t is not None]
    except yaml.YAMLError:
        return False  # documents_of says what is wrong
    return not any(isinstance(f.get("services"), yaml.MappingNode) or {"kind", "apiVersion"} <= set(f) for f in trees)


def given_by(path: str, framework: str = "") -> list[Given]:
    """What a file gives. `framework`: the stack whose own settings file it is."""
    found = []
    for rows in documents_of(path, bool(framework)):
        profiles = [v for n, _, v, _ in rows
                    if framework == "java" and re.match(r"spring\.(?:config\.activate\.on-profile|profiles)(?:[.\[]\d|$)", n)]
        found += [given(n, f"{path}:{line}", v, framework == "java", owners=owners, profile=",".join(profiles) or None)
                  for n, line, v, owners in rows if n]
    return found


def profile_matches(expression: str | None, active: set) -> bool:
    """`live`, `!live`, `live & eu`, `live | trial`; parentheses are read as if they were not there."""
    if expression is None:
        return True
    return any(all((term.strip(" ()!") in active) != term.strip(" ()").startswith("!") for term in option.split("&"))
               for option in re.split(r"[,|]", expression))


def terraform_values() -> list[tuple[str, str, str]]:
    """(name, where, value) of the defaults of Terraform variables, and of the variables files."""
    rows = []
    for path in sorted(p for pattern in ("*.tf", "*.tfvars") for p in Path(".").rglob(pattern)):
        if SKIPPED_DIRS & {p.lower() for p in path.parts[:-1]}:
            continue
        text = re.sub(r'"(?:\\.|[^"\\\n])*"|(#[^\n]*|//[^\n]*|/\*[\s\S]*?\*/)',
                      lambda m: re.sub(r"[^\n]", " ", m.group()) if m.group(1) else m.group(),
                      path.read_text(encoding="utf-8", errors="replace"))
        if path.suffix == ".tfvars":
            found = [(m.group(1), m.start(2), m.group(2)) for m in re.finditer(r'^\s*(\w+)\s*=\s*"([^"\n]+)"', text, re.M)]
        else:
            found = []
            for match in re.finditer(r'\bvariable\s+"([^"]+)"\s*(\{)', text):
                body = text[match.end():closing(text, match.start(2))]
                default = re.search(r'(?:^|\s)default\s*=\s*"((?:\\.|[^"\\\n])+)"', body)
                if default:
                    found.append((match.group(1), match.end() + default.start(1), default.group(1)))
        rows += [(name, f"{path.as_posix()}:{line_of(text, at)}", value) for name, at, value in found]
    return rows


# ---------------------------------------------------------------- code

TOKENS = re.compile(r'"""[\s\S]*?"""|\$?@\$?"(?:[^"]|"")*"|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\''
                    r"|(//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))")
KEY = r'(?:"[^"{}$]+"|nameof\(\s*[\w.]+\s*\)|[A-Za-z_][\w.]*)'
SECTION = rf"[?!]?\s*\.\s*Get(?:Required)?Section\(\s*({KEY})\s*\)\s*!?"
OR_ELSE = r"(\?\?(?!\s*throw\b))?"
ACCESS = re.compile(
    rf"(?=\S)(?P<root>\b[\w.]*\w)?(?P<chain>(?:\s*{SECTION.replace('(' + KEY + ')', KEY)})*)\s*"
    rf"(?:[?!]?\s*\[\s*(?P<index>{KEY})\s*\]\s*!?(?!\s*=[^=>])\s*(?P<or1>{OR_ELSE})"
    rf"|[?!]?\s*\.\s*GetValue(?P<typed><[^>()]+>+)?\(\s*(?P<value>{KEY})\s*(?P<or2>,)?"
    rf"|[?!]?\s*\.\s*GetConnectionString\(\s*(?P<connection>{KEY})\s*\)\s*!?\s*(?P<or3>{OR_ELSE})"
    r"|[?!]?\s*\.\s*Get<(?P<type>\w+)>\(|(?<=\))|(?<=!))")
# Not every `...Config`: a Kafka `producerConfig` is no configuration of the project.
CONFIGURATION = re.compile(r"(?:^|\.)_?(?:\w*[cC]onfiguration(?:Root|Manager)?|(?:[cC]|(?:app|my|host|root)C)onfig(?:Root)?|cfg)$")
SERVED = re.compile(r"<IConfiguration(?:Root)?>\(\s*\)\s*!?\s*$")
VARIABLE = re.compile(rf"\bGetEnvironmentVariable\(\s*({KEY})\s*\)\s*{OR_ELSE}")
BOUND = re.compile(r"\.\s*(?:Configure<(\w+)>|AddOptions(?:WithValidateOnStart)?<(\w+)[^>()]*>\([^()]*\)\s*\.\s*"
                   r"(?:Bind(?P<named>Configuration)?))(\()")
JAVA_VALUE = re.compile(r'@Value\(\s*(?:value\s*=\s*)?"((?:\\.|[^"\\])*)"')
JAVA_READ = re.compile(r'\bSystem\.getenv\(\s*"([^"]+)"\s*\)|(?:\b\w*[eE]nv(?:ironment)?|\bgetEnvironment\(\s*\))'
                       r'\s*\.get(?:Required)?Property\(\s*"([^"]+)"\s*(,)?')
# With `System.getProperty`: the option of the command line that gives it is in no file.
JAVA_UNKNOWN = re.compile(r'\b(?!\w*[eE]nv(?:ironment)?\b)\w+\s*\.getProperty\(\s*"([^"]+)"')
OF_THE_JVM = re.compile(r"(?:random|java|javax|jdk|sun|user|os|http|https|ftp|catalina|jboss|jetty)\."
                        r"|(?:file|path|line)\.separator$|\w+\.encoding$|socksProxy")
OWN_NAME = re.compile(r'ConfigurationKeyName\(\s*"([^"]+)"|@Name\(\s*"([^"]+)"')
ATTRIBUTES = re.compile(r'(?:\[(?:"(?:\\.|[^"\\])*"|[^\]"])*\]\s*)*(?:\b(?:public|required|virtual)\s+)*\Z')
JAVA_BOUND = re.compile(r'@ConfigurationProperties\(\s*(?:(?:prefix|value)\s*=\s*)?"([^"]+)"[^)]*\)'
                        r"(?:\s*@\w+(?:\([^)]*\))?)*\s*(?:(?:public|final)\s+)*(?:(?:class|record)\s+(\w+))?")
BRANCHES = {
    "dotnet": re.compile(r'\.Is(Production|Staging)\(\)|\.IsEnvironment\(\s*"([^"]+)"'
                         r'|\bEnvironmentName\s*(?:==|!=|is|\.Equals\()\s*"([^"]+)"'),
    "java": re.compile(r'@Profile\(\s*\{?\s*"!?([^"]+)"|\.acceptsProfiles\(()|\.getActiveProfiles\(()'),
}
PROPERTY = {
    "dotnet": re.compile(r"\bpublic\s+(?:required\s+|virtual\s+)*(?P<type>[\w.<>,\[\] ]+?\??)\s+(?P<name>\w+)\s*"
                         r"\{\s*get;\s*(?:set|init);\s*\}\s*(?:=\s*(?P<value>[^;]+);)?"),
    "java": re.compile(r"(?P<note>(?:@\w+(?:\([^)]*\))?\s*)*)\b(?:private|protected|public)\s+(?!static\b)(?:final\s+)?"
                       r"(?P<type>[\w.<>,\[\] ]+?)\s+(?P<name>\w+)\s*(?:=\s*(?P<value>[^;]+))?;"),
}
PARAMETER = re.compile(r"(?P<note>(?:(?:\[[^\]]*\]|@\w+(?:\([^)]*\))?)\s*)*)(?P<type>[\w.<>,\[\] ]+?\??)\s+(?P<name>\w+)\s*"
                       r"(?:=\s*(?P<value>.+))?\s*$", re.DOTALL)
NO_VALUE = {"null", "null!", "default", "default!", '""', "string.Empty", "String.Empty"}


def without_comments(text: str) -> str:
    return TOKENS.sub(lambda m: re.sub(r"[^\n]", " ", m.group()) if m.group(1) else m.group(), text)


def closing(text: str, opening: int) -> int:
    """The offset of the bracket that closes the one at `opening`."""
    pair, depth = {"{": "{}", "(": "()"}[text[opening]], 0
    for match in re.compile(rf'"(?:\\.|[^"\\\n])*"|[{re.escape(pair)}]').finditer(text, opening):
        depth += {pair[0]: 1, pair[1]: -1}.get(match.group(), 0)
        if not depth:
            return match.start()
    return len(text)


def split_parameters(text: str) -> list[tuple[int, str]]:
    parts, depth, start = [], 0, 0
    for match in re.finditer(r'"(?:\\.|[^"\\\n])*"|[(<\[{]|[)>\]}]|,', text):
        token = match.group()
        depth += 1 if token in "(<[{" else -1 if token in ")>]}" else 0
        if token == "," and not depth:
            parts.append((start, text[start:match.start()]))
            start = match.end()
    return [*parts, (start, text[start:])]


DECLARED = re.compile(r"\b(partial\s+)?(?:class|record(?:\s+(?:class|struct))?|struct)\s+(?!(?:class|struct)\b)(\w+)\b(\s*<)?"
                      r"(?=[^({;]*[({])")
DEEPEST = 5  # types inside types: entities that refer to each other have no end


class Reader:
    """Reads the source of one service."""

    def __init__(self, service: str, stack: str, files: dict):
        self.service, self.stack = service, stack
        self.files = {path: without_comments(text) for path, text in files.items()}
        self.reads, self.sections, self.untyped, self.branches, self.built, self.unknown = [], [], [], [], [], []
        self.typed = set()  # prefixes a type was found for
        self.declared, generic = {}, {}  # name of a type -> (path, offset, partial) of its declarations
        for path, text in self.files.items():
            for match in DECLARED.finditer(text):
                (generic if match.group(3) else self.declared).setdefault(match.group(2), []).append(
                    (path, match.start(), bool(match.group(1))))
        self.declared = {**generic, **self.declared}  # `Card<T>` only when there is no plain `Card`

    def run(self) -> Code:
        for path, text in self.files.items():
            (self.dotnet if self.stack == "dotnet" else self.java)(path, text)
            self.branches += [(f"{path}:{line_of(text, m.start())}", next((g for g in m.groups() if g), ""))
                              for m in BRANCHES[self.stack].finditer(text)]
        return Code(self.reads, list(dict.fromkeys(self.sections)),
                    [p for p in dict.fromkeys(self.untyped) if p not in self.typed], self.branches,
                    list(dict.fromkeys(self.built)), list(dict.fromkeys(self.unknown)))

    def add(self, name: str, where: str, default: bool) -> None:
        self.reads.append(Read((name,), self.service, where, default))

    def key(self, text: str) -> str | None:
        """The name a key stands for: a literal, nameof, or a constant of the service."""
        if text.startswith('"'):
            return text[1:-1]
        if text.startswith("nameof("):
            return text[7:-1].strip().rpartition(".")[2]
        owner, _, name = text.rpartition(".")
        values, constant = set(), re.compile(rf'\bconst\s+string\s+{re.escape(name)}\s*=\s*"([^"]+)"')
        for path, source in self.files.items():
            inside = [source[a:b] for a, b, _ in self.declarations(owner.rpartition(".")[2], source)] if owner else [source]
            values |= {v for part in inside for v in constant.findall(part)}
        return values.pop() if len(values) == 1 else None

    def dotnet(self, path: str, text: str) -> None:
        held = {}  # variable -> the section it holds
        for match in ACCESS.finditer(text):
            parts, root = match.groupdict(), match["root"] or ""
            chain = [self.key(k) for k in re.findall(SECTION, parts["chain"])]
            last = parts["index"] or parts["value"] or parts["connection"]
            at = match.start("chain") + len(parts["chain"]) - len(parts["chain"].lstrip()) if chain else next(
                (match.start(k) for k in ("index", "value", "connection") if parts[k]), match.start())
            where = f"{path}:{line_of(text, at)}"
            if not chain and (parts["type"] or not last or not (
                    parts["connection"] or root in held or CONFIGURATION.search(root)
                    or SERVED.search(text[max(0, match.start() - 200):match.start()]))):
                if parts["typed"] and last.startswith('"'):
                    self.unknown.append((where, last[1:-1]))
                continue
            names = [*([held[root]] if root in held else []), *chain, *([self.key(last)] if last else [])]
            if None in names:
                self.built.append(where)
            elif last:
                start = ["ConnectionStrings"] if parts["connection"] else []
                self.add(":".join([*names[:-1], *start, names[-1]]), where, bool(parts["or1"] or parts["or2"] or parts["or3"]))
            else:
                self.bind(":".join(names), parts["type"], (path, 0, 0))
                variable = re.search(r"(\w+)\s*=\s*$", text[:match.start()][-80:])
                if variable:
                    held[variable.group(1)] = ":".join(names)
        for match in VARIABLE.finditer(text):
            name, where = self.key(match.group(1)), f"{path}:{line_of(text, match.start())}"
            self.built.append(where) if name is None else self.add(name, where, bool(match.group(2)))
        for match in BOUND.finditer(text):
            argument = text[match.end():closing(text, match.start(4))]
            keys = [argument.split(",")[0].strip()] if match["named"] else re.findall(SECTION, argument)
            names = [self.key(k) for k in keys]
            if None in names:
                self.built.append(f"{path}:{line_of(text, match.start(4))}")
            elif names:
                self.bind(":".join(names), match.group(1) or match.group(2), (path, 0, 0))

    def java(self, path: str, text: str) -> None:
        for match in JAVA_VALUE.finditer(text):
            self.reads += placeholder_reads(match.group(1), self.service, f"{path}:{line_of(text, match.start())}")
        for match in JAVA_READ.finditer(text):
            if match.group(2) and RUNTIME_NAMES.match(match.group(2)):
                continue
            self.add(match.group(1) or match.group(2), f"{path}:{line_of(text, match.start())}", bool(match.group(3)))
        self.unknown += [(f"{path}:{line_of(text, m.start())}", m.group(1)) for m in JAVA_UNKNOWN.finditer(text)
                         if not (m.group().startswith("System") and OF_THE_JVM.match(m.group(1)))]
        for match in JAVA_BOUND.finditer(text):
            self.bind(match.group(1), match.group(2), (path, match.start(), match.end() + 1))

    def bind(self, prefix: str, kind: str | None, near: tuple) -> None:
        self.sections.append(prefix)
        if kind and self.members(prefix, kind, near, ()):
            self.typed.add(prefix)
        else:
            self.untyped.append(prefix)

    def types(self, kind: str, near: tuple) -> list[tuple[str, int]] | None:
        """(path, offset) of the declaration of a type, or of its parts: inside the type that uses it, else in the same
        file, else anywhere. None when several types have that name there."""
        every = self.declared.get(kind, [])
        path, start, end = near
        for close in ([t for t in every if t[0] == path and start <= t[1] < end], [t for t in every if t[0] == path], every):
            if close:
                if all(partial for _, _, partial in close):
                    close = every
                return [t[:2] for t in close] if len(close) == 1 or all(t[2] for t in close) else None
        return []

    def declarations(self, kind: str, text: str, only: int | None = None) -> list[tuple[int, int, bool]]:
        """(start, end, positional) of the parameters and of the body of a type; `only`: declared at that offset."""
        found = []
        declared = re.compile(rf"\b(?:partial\s+)?(?:class|record(?:\s+(?:class|struct))?|struct)\s+{re.escape(kind)}\b[^({{;]*([({{])")
        for match in declared.finditer(text) if only is None else filter(None, [declared.match(text, only)]):
            opening = match.start(1)
            end = closing(text, opening)
            if text[opening] == "(":
                found.append((opening + 1, end, True))
                body = re.compile(r"[^{;]*(\{)").match(text, end)
                if not body:
                    continue
                opening, end = body.start(1), closing(text, body.start(1))
            found.append((opening + 1, end, False))
        return found

    def members(self, prefix: str, kind: str, near: tuple, seen: tuple) -> bool:
        """Add a read for each setting of an options type; False when the source does not show which type it is."""
        found, sep = self.types(kind, near), ":" if self.stack == "dotnet" else "."
        if found is None and seen:  # a member with a type of a name used twice: said, not guessed
            self.untyped.append(prefix)
            return True
        if found and len(seen) >= DEEPEST:
            self.untyped.append(sep.join(prefix.split(sep)[:2]) + f"{sep}…")
            return True
        for path, offset in found or []:
            text = self.files[path]
            for start, end, positional in self.declarations(kind, text, offset):
                body = text[start:end]
                for nested in re.finditer(r"\b(?:class|record|struct|enum|interface)\s+\w+[^{;]*(\{)", body):
                    if body[nested.start(1)] != "{":  # inside one already blanked
                        continue
                    stop = closing(body, nested.start(1))
                    body = body[:nested.start()] + re.sub(r"[^\n]", " ", body[nested.start():stop + 1]) + body[stop + 1:]
                members = ([(at + len(part) - len(part.lstrip()), m) for at, part in split_parameters(body)
                            for m in [PARAMETER.match(part.strip())] if m] if positional
                           else [(m.start("type"), m) for m in PROPERTY[self.stack].finditer(body)])
                whole = closing(text, text.find("{", offset)) if "{" in text[offset:] else end
                for at, member in members:
                    above = ATTRIBUTES.search(body[max(0, at - 400):at]).group()
                    own = OWN_NAME.search((member.groupdict().get("note") or "") + above)
                    name = next(g for g in own.groups() if g) if own else member["name"]
                    self.member(f"{prefix}{sep}{name}", member, f"{path}:{line_of(text, start + at)}",
                                (path, offset, whole), (*seen, kind))
        return bool(found)

    def member(self, name: str, member, where: str, near: tuple, seen: tuple) -> None:
        kind, value = member["type"].strip(), (member["value"] or "").strip()
        note = member.groupdict().get("note") or ""
        if kind.endswith("?") or kind.startswith("Optional<") or "@Nullable" in note:
            return
        if kind in seen or self.members(name, kind, near, seen):
            return  # a type that holds itself has no end
        if value.startswith(("new", "[", "Array.Empty", "List.of", "Map.of", "Set.of")):
            return  # a list or a map that may be empty
        self.add(name, where, value not in NO_VALUE if value else kind in ("bool", "boolean") or "@DefaultValue" in note)


def placeholder_reads(text: str, service: str, where: str, only: str | None = None) -> list[Read]:
    return [Read(chain, service, where, default is not None, only) for _, _, chain, default in references(text, True)
            if not RUNTIME_NAMES.match(chain[0])]


def source_files(service: dict) -> dict:
    """path -> text of the source of a service."""
    found = set()
    for folder in [service["path"], *(service.get("also") or [])]:
        root = Path(folder)
        if not root.is_dir():
            raise NotRun(f"service {service['name']}: no folder {folder}")
        found |= {p for p in root.rglob(f"*{SUFFIXES[service['stack']]}")
                  if not SKIPPED_DIRS & {part.lower() for part in p.relative_to(root).parts[:-1]}}
    return {p.as_posix(): p.read_text(encoding="utf-8-sig", errors="replace") for p in sorted(found)}


def own_files(service: dict, runtime: str | None) -> list[str]:
    """The settings files the framework loads: common to every environment, or of the one named."""
    root = Path(service["path"])
    if service["stack"] == "dotnet":
        wanted = [f"appsettings.{runtime}.json" if runtime else "appsettings.json"]
    elif service["stack"] == "java":
        suffixes = [f"-{p.strip()}" for p in runtime.split(",")] if runtime else [""]
        wanted = [f"application{s}{ext}" for s in suffixes for ext in (".yml", ".yaml", ".properties")]
        root = root / "src/main/resources" if (root / "src/main/resources").is_dir() else root
    else:
        return []
    return [(root / w).as_posix() for w in wanted if (root / w).is_file()]
