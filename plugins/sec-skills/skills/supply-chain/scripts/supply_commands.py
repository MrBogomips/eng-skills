"""The commands of scripts and CI workflows, split into words as a shell splits them, and the options that give a build a source."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Iterator

import sec_common as common
from supply_model import SECRET, Project, without_secrets

SCRIPT_SUFFIXES = (".sh", ".ps1", ".cmd", ".bat", ".yml", ".yaml", ".rsp")
SCRIPT_NAMES = ("dockerfile", "containerfile", "makefile", "jenkinsfile", "justfile")
IMAGE_NAMES = ("dockerfile", "containerfile")
TOOLS = {"maven": re.compile(r"\bmvnw?\b(?!-)"), "gradle": re.compile(r"\bgradlew?\b(?!-)"),
         "nuget": re.compile(r"\b(?:dotnet|nuget|msbuild)(?:\.exe)?(?![\w.:/\\-])", re.IGNORECASE)}
MENTIONED = re.compile(r"mvn|gradle|dotnet|nuget|msbuild", re.IGNORECASE)
SHOWN = {"maven": "mvn", "gradle": "gradle", "nuget": "dotnet"}
QUOTED = {'"': re.compile(r'"((?:[^"\\]|\\.)*)"', re.DOTALL), "'": re.compile(r"'([^']*)'")}
POWERSHELL = {**QUOTED, '"': re.compile(r'"([^"]*)"')}              # `\` is a character like any other
CMD = {'"': POWERSHELL['"']}                                        # and so is `'`
PLAIN = re.compile(r"[^\s\"'\\;&|$(){}]+")
MSBUILD_PROPERTY = re.compile(r"(?:--?|/)(?:p|property)[:=]", re.IGNORECASE)
VARIABLE = re.compile(r"\$|%[A-Za-z_]\w*%|%~\w")
PLAIN_VALUE = re.compile(r"[\w./:\\@~%?&=,;${}*-]*")
GIVEN_NAME = re.compile(r"(?<![\w.-])([\w.-]+)=[^\s;]+")


@dataclass(frozen=True)
class Command:
    """One run of a build tool: its words, without their quotes, from the name of the tool on."""
    file: str
    line: int
    tool: str
    words: tuple


@dataclass(frozen=True)
class Given:
    """What a command gives the build: a source, or a file that can hold some."""
    text: str               # the option and its value, as the report shows them
    file: str = ""


def _masked(text: str) -> str:
    return without_secrets(GIVEN_NAME.sub(lambda m: f"{m.group(1)}=***" if SECRET.search(m.group(1)) else m.group(0), text))


def subject(command: Command, given: list[Given]) -> str:
    """What the command gives the build, and a mark of the whole command: an exception is for this one and no other.

    The other words are not shown, nor is a value that is more than a path or an address: no name gives away the secrets they hold.
    """
    options = (g.text.partition(" ") for g in given)
    shown = " ".join([SHOWN[command.tool], *(f"{name} {value if PLAIN_VALUE.fullmatch(value) else '***'}".strip() if space else name
                                             for name, space, value in options)])
    mark = hashlib.sha256(" ".join(_masked(w) for w in command.words).encode("utf-8", "replace")).hexdigest()[:8]
    shown = _masked(shown)
    return f"{shown if len(shown) <= 160 else shown[:140] + '...'} #{mark}"


def is_script(name: str) -> bool:
    return name.endswith(SCRIPT_SUFFIXES) or name.startswith(SCRIPT_NAMES)


def split(line: str, quotes: dict = QUOTED) -> list[list[str]]:
    """The commands of a line, each as its words. A quote that never closes is a character like any other."""
    out: list[list[str]] = [[]]
    text, at, inside, never, escapes = [], 0, 0, set(), quotes is QUOTED

    def end_word() -> None:
        if text:
            out[-1].append("".join(text))
            text.clear()

    while at < len(line):
        ch, plain = line[at], PLAIN.match(line, at)
        quoted = quotes[ch].match(line, at) if ch in quotes and ch not in never else None
        if ch == "," and line[at - 1:at] in quotes and line[at + 1:at + 2] in quotes:
            end_word()                              # `["mvn","-s","x"]`
            at += 1
        elif plain:
            text.append(plain.group(0))
            at = plain.end()
        elif quoted:
            text.append(re.sub(r'\\(["\\$`])', r"\1", quoted.group(1)) if ch == '"' and escapes else quoted.group(1))
            text.append("")                         # `''` is a word too
            at = quoted.end()
        elif ch.isspace():
            end_word()
            at += 1
        elif escapes and ch == "\\" and line[at + 1:at + 2] in tuple(" \"';&|"):
            text.append(line[at + 1])
            at += 2
        elif ch in ";&|" and not inside and not _in_a_word(line, at, text):
            end_word()
            out.append([])
            at += 1
        else:
            never.update(ch if ch in quotes else "")
            inside += 1 if line[at:at + 2] in ("$(", "${") else -1 if ch in ")}" and inside else 0
            text.append(ch)
            at += 1
    end_word()
    return out


def _in_a_word(line: str, at: int, text: list[str]) -> bool:
    """`2>&1`, and the `;` between two properties of MSBuild."""
    if line[at] == "&":
        return line[at - 1:at] == ">" or line[at + 1:at + 2] == ">"
    return line[at] == ";" and bool(text) and bool(MSBUILD_PROPERTY.match("".join(text[:4]))) and not line[at + 1:at + 2].isspace()


def _in_code(words: list[str], quotes: dict, depth: int = 0) -> list[str]:
    """The words, with those of a text that code puts together, `"mvn " + args + " -s x"`, or that holds options of its own."""
    out = []
    for before, word, after in zip(["", *words], words, [*words[1:], ""]):
        joined, options = "+" in (before, after), re.search(r"\s(?:-|/p)", word) and not word.startswith("-")
        parts = split(word, quotes) if depth < 3 and (joined and re.search(r"[\s'\"]", word) or options) else []
        apart = joined or len(parts) == 1 or not any(tool.search(word) for tool in TOOLS.values())      # not `"cd x && mvn -s y"`
        out += _in_code([w for part in parts for w in part], quotes, depth + 1) if parts and apart else [word]
    return out


def _commands_of(file: str, number: int, line: str, quotes: dict, depth: int = 0) -> Iterator[Command]:
    for words in split(line, quotes):
        words, seen = _in_code(words, quotes), set()
        for index, word in enumerate(words):
            for tool, name in TOOLS.items():
                if not name.search(word):
                    continue
                if re.search(r"\s", word) and depth < 3:        # `sh -c "mvn ..."`, or the text of a YAML key
                    yield from (c for c in _commands_of(file, number, word, quotes, depth + 1) if c.tool == tool)
                if tool not in seen:                            # it has every word after it, those of a second name too
                    seen.add(tool)
                    yield Command(file, number, tool, tuple(words[index:]))


def commands(files: Project) -> list[Command]:
    """What scripts and CI workflows run. A script that is a link to outside the project is for the check of the sources to refuse."""
    out = []
    for name in files.matching(is_script, refuse=False):
        low = name.lower()
        quotes = CMD if low.endswith((".cmd", ".bat")) else POWERSHELL if low.endswith(".ps1") else QUOTED
        for number, line in lines(common.read_source(files.root / name)):
            line = f"msbuild {line}" if name.lower().endswith(".rsp") else line
            if MENTIONED.search(line):
                out += _commands_of(name, number, line, quotes)
    return out


def lines(text: str) -> list[tuple[int, str]]:
    """The lines of a script, each joined with those that continue it, with the number of the first. No comments."""
    out: list[tuple[int, list[str]]] = []
    going_on, folded = False, -1
    for number, line in enumerate(text.splitlines(), start=1):
        if re.match(r"\s*(?:#|//|::|rem\s)", line, re.IGNORECASE):
            continue
        indent = len(line) - len(line.lstrip())
        folded = folded if not line.strip() or indent > folded else -1
        ended = line.rstrip()
        goes_on = ended.endswith(("\\", "`", "^"))
        ended = f"{ended[:-1].rstrip()} " if goes_on else line
        if going_on or folded >= 0:
            out[-1][1].append(f" {ended.strip()} ")
        else:
            out.append((number, [ended]))
        going_on = goes_on
        if folded < 0 and re.search(r":\s*>[-+\d]*$", line.rstrip()):          # a YAML text folded on one line
            folded = indent
    return [(number, "".join(parts)) for number, parts in out]


# ---------------------------------------------------------------------------- options

def _pairs(command: Command) -> Iterator[tuple[str, str]]:
    """Each word with the one after it, without the commas of a list: `["mvn", "-s", "x"]`."""
    words = [w.rstrip(",") for w in command.words[1:]]
    return zip(words, [*words[1:], ""])


def _value(text: str) -> str:
    """The value of an option, without what closes the text around the command."""
    text = text.strip("\"'`,]") or text
    return text.rstrip(")") if text.count(")") > text.count("(") else text


def maven_options(command: Command) -> list[Given]:
    """Settings, repositories and POMs."""
    out = []
    for word, after in _pairs(command):
        settings = re.match(r"-g?s(?![-\s])|--(?:global-)?settings(?:=|$)", word)
        value = _value(word[settings.end():] or after) if settings else ""
        out += [Given(f"{settings.group(0).rstrip('=')} {value}")] if value else []
        given = after if word in ("-D", "--define") else re.sub(r"^(?:-D|--define=)", "", word)
        out += [Given("-D" + _value(given).replace("=", " ", 1))] if given.startswith(("remoteRepositories=", "maven.repo.remote=")) else []
        pom = re.fullmatch(r"(?:-f(?!ae$|f$|n$|ail-)|--file(?==|$))=?(.*)", word)
        value = _value(pom.group(1) or after) if pom else ""
        out += [Given(f"-f {value}", value)] if value else []
    return out


def gradle_options(command: Command) -> list[Given]:
    """Init scripts."""
    given = [(re.fullmatch(r"(?:-I|--init-script(?==|$))=?(.*)", word), after) for word, after in _pairs(command)]
    values = [_value(m.group(1) or after) for m, after in given if m]
    return [Given(f"-I {value}", value) for value in values if value]


def _added(words: list[str]) -> str:
    """The address `add source` gives: any of its words can be it."""
    return next((w.rstrip(";") for w in words if re.match(r"\w+://", w)), "")


def nuget_options(command: Command) -> list[Given]:
    """Sources and settings files. What an option means depends on the verbs before it: a command can name the tool more than once."""
    out, own, restores, exe = [], False, False, False           # what `dotnet` itself runs, with `-s`; what nuget.exe restores
    words = [_value(w) for w in command.words]
    for index, (word, after) in enumerate(zip([w.rstrip(",") for w in command.words], [*words[1:], ""])):
        low, tool = word.lower(), TOOLS["nuget"].search(word)
        if tool and (index == 0 or not low.startswith("-") and not MSBUILD_PROPERTY.match(word)):
            verb = " ".join(words[index + 1:index + 4]).lower()
            if not tool.group(0).lower().startswith("nuget"):
                own, restores = own or not verb.startswith("nuget"), restores or bool(re.match(r"(?:restore|add|package)\b", verb))
            elif re.match(r"push\b", verb):                     # its source is where it writes
                own = restores = exe = False
            elif re.match(r"sources? (?:add|update)\b|(?:add|update) source\b", verb):
                return [*out, Given("add"), Given("source " + _added(words[index + 1:]))]
            exe = exe or bool(re.match(r"(?:restore|install|update)\b", verb)) and "nuget" in tool.group(0).lower()
            continue
        source = re.fullmatch(r"(--(?:add-|nuget-)?source|-s)(?:[=:](.*))?", word, re.IGNORECASE)
        if source and own and (restores or low.startswith("--")) or exe and low in ("-source", "-fallbacksource"):
            out.append(Given(f"{source.group(1) if source else word} {_value(source and source.group(2) or after)}"))
        settings = re.fullmatch(r"--?configfile(?:[=:](.*))?", word, re.IGNORECASE)
        value = _value(settings.group(1) or after) if settings else ""
        out += [Given(f"--configfile {value}", value)] if value else []
        given = MSBUILD_PROPERTY.match(word)
        properties = word[given.end():] if given else after if low in ("-p", "/p", "-property", "/property", "--property") else ""
        for one in re.split(r"[;,](?=\s*\w+=)", properties):
            name, _, value = one.strip().partition("=")
            if name.lower() in ("restoresources", "restoreadditionalprojectsources", "restoreconfigfile") and _value(value):
                out.append(Given(f"-p:{name} {_value(value)}", _value(value) if name.lower() == "restoreconfigfile" else ""))
    return out


OPTIONS = {"maven": maven_options, "gradle": gradle_options, "nuget": nuget_options}
