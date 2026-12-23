"""The commands of scripts and CI workflows, split into words as a shell splits them, and the options that give a build a source."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator

import sec_common as common
from supply_model import SECRET, Project, without_secrets
from supply_text import shortened

SCRIPT_SUFFIXES = (".sh", ".ps1", ".cmd", ".bat", ".yml", ".yaml", ".rsp")
SCRIPT_NAMES = ("dockerfile", "containerfile", "makefile", "jenkinsfile", "justfile")
IMAGE_NAMES = ("dockerfile", "containerfile")
TOOLS = {"maven": re.compile(r"\bmvnw?\b"), "gradle": re.compile(r"\bgradlew?\b"),
         "nuget": re.compile(r"\b(?:dotnet|nuget|msbuild)(?:\.exe)?(?!\S)", re.IGNORECASE)}
QUOTED = {'"': re.compile(r'"((?:[^"\\]|\\.)*)"', re.DOTALL), "'": re.compile(r"'([^']*)'")}
PLAIN = re.compile(r"[^\s\"'\\;&|$(){}]+")
MSBUILD_PROPERTY = re.compile(r"(?:--?|/)(?:p|property)[:=]", re.IGNORECASE)
VARIABLE = re.compile(r"\$|%[A-Za-z_]\w*%|%~\w")
NAMED = re.compile(r"([\w.-]+)\s*[=:](?!//)")


@dataclass(frozen=True)
class Word:
    text: str               # without its quotes
    raw: str


@dataclass(frozen=True)
class Command:
    """One run of a build tool: its words from the name of the tool on."""
    file: str
    line: int
    tool: str
    words: tuple

    def shown(self) -> str:
        """The command without its secrets, whole when it is short: an exception is given to this text and no other."""
        nuget = self.tool == "nuget" and any(w.text.lower() == "nuget" for w in self.words[:2])
        out, hidden = [], False
        for word in self.words:
            text = without_secrets(word.text)
            named = next((m for m in NAMED.finditer(text) if SECRET.search(m.group(1))), None)
            option = re.fullmatch(r"(?:--?|/)[\w.-]+", text)
            if hidden and not re.fullmatch(r"--?[A-Za-z][\w-]*", text):
                out.append("***")
                hidden = False
                continue
            out.append(f"{text[:named.end()]}***" if named else without_secrets(word.raw))
            hidden = bool(option and (SECRET.search(text) and not re.search("clear-?text$", text, re.IGNORECASE)
                                      or nuget and text.lower() in ("-p", "-u")))
        return shortened(" ".join(out))


def is_script(name: str) -> bool:
    return name.endswith(SCRIPT_SUFFIXES) or name.startswith(SCRIPT_NAMES)


def split(line: str) -> list[list[Word]]:
    """The commands of a line, each as its words. A quote that never closes is a character like any other."""
    out: list[list[Word]] = [[]]
    text, begin, at, inside, never = [], 0, 0, 0, set()

    def end_word() -> None:
        if text:
            out[-1].append(Word("".join(text), line[begin:at]))
            text.clear()

    while at < len(line):
        ch, begin = line[at], begin if text else at
        plain = PLAIN.match(line, at)
        quoted = QUOTED[ch].match(line, at) if ch in QUOTED and ch not in never else None
        if plain:
            text.append(plain.group(0))
            at = plain.end()
        elif quoted:
            text.append(re.sub(r'\\(["\\$`])', r"\1", quoted.group(1)) if ch == '"' else quoted.group(1))
            text.append("")                         # `''` is a word too
            at = quoted.end()
        elif ch.isspace():
            end_word()
            at += 1
        elif ch == "\\" and line[at + 1:at + 2] in tuple(" \"';&|"):
            text.append(line[at + 1])
            at += 2
        elif ch in ";&|" and not inside and not _in_a_word(line, at, text):
            end_word()
            out.append([])
            at += 1
        else:
            never.update(ch if ch in QUOTED else "")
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


def _commands_of(file: str, number: int, line: str, depth: int = 0) -> Iterator[Command]:
    for words in split(line):
        seen = set()
        for index, word in enumerate(words):
            for tool, name in TOOLS.items():
                if not name.search(word.text):
                    continue
                if re.search(r"\s", word.text):     # `sh -c "mvn ..."`, or the text of a YAML key
                    if depth < 3:
                        yield from (c for c in _commands_of(file, number, word.text, depth + 1) if c.tool == tool)
                elif tool not in seen:
                    seen.add(tool)
                    yield Command(file, number, tool, tuple(words[index:]))


def commands(files: Project) -> list[Command]:
    """What scripts and CI workflows run. A script that is a link to outside the project is for the check of the sources to refuse."""
    out = []
    for name in files.matching(is_script, refuse=False):
        for number, line in lines(common.read_source(files.root / name)):
            line = f"msbuild {line}" if name.lower().endswith(".rsp") else line
            if any(tool.search(line) for tool in TOOLS.values()):
                out += _commands_of(name, number, line)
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
    """Each word with the one after it."""
    words = [w.text for w in command.words[1:]]
    return zip(words, [*words[1:], ""])


def _value(text: str) -> str:
    """The value of an option, without what closes the text around the command."""
    text = text.strip("\"'`,]")
    return text.rstrip(")") if text.count(")") > text.count("(") else text


def maven_options(command: Command) -> tuple[bool, list[str]]:
    """Whether the command gives settings or repositories, and the POMs it names."""
    adds, poms = False, []
    for word, after in _pairs(command):
        settings = re.match(r"-g?s(?![-\s])|--(?:global-)?settings(?:=|$)", word)
        given = after if word in ("-D", "--define") else re.sub(r"^(?:-D|--define=)", "", word)
        adds = adds or bool(settings and (word[settings.end():] or after)) or given.startswith(("remoteRepositories=", "maven.repo.remote="))
        pom = re.fullmatch(r"(?:-f(?!ae$|f$|n$|ail-)|--file(?==|$))=?(.*)", word)
        if pom and _value(pom.group(1) or after):
            poms.append(_value(pom.group(1) or after))
    return adds, poms


def gradle_options(command: Command) -> tuple[bool, list[str]]:
    """The init scripts the command names."""
    given = [(re.fullmatch(r"(?:-I|--init-script(?==|$))=?(.*)", word), after) for word, after in _pairs(command)]
    return False, [_value(m.group(1) or after) for m, after in given if m and _value(m.group(1) or after)]


def nuget_options(command: Command) -> tuple[bool, list[str]]:
    """Whether the command gives a source, and the settings files it names."""
    words = [w.text.lower() for w in command.words]
    nuget = words[0].startswith("nuget") or not words[0].startswith(("dotnet", "msbuild")) and "nuget" in words[0]
    verb = " ".join(words[1:4])
    adds = bool(re.match(r"sources? (?:add|update)\b" if nuget else r"nuget (?:add|update) source\b", verb))
    files, own = [], not nuget and words[1:2] != ["nuget"]
    for word, after in _pairs(command):
        low = word.lower()
        if nuget:
            adds = adds or bool(re.match(r"(?:restore|install|update)\b", verb)) and low in ("-source", "-fallbacksource") and bool(after)
        elif own:
            adds = adds or bool(re.match(r"--(?:add-|nuget-)?source(?:[=:]|$)", low))
            adds = adds or bool(re.match(r"(?:restore|add|package)\b", verb)) and bool(re.match(r"-s(?:[=:]|$)", low))
        settings = re.fullmatch(r"--?configfile(?:[=:](.*))?", word, re.IGNORECASE)
        if settings:
            files.append(_value(settings.group(1) or after))
        given = MSBUILD_PROPERTY.match(word)
        properties = word[given.end():] if given else after if low in ("-p", "/p", "-property", "/property", "--property") else ""
        for one in re.split("[;,]", properties):
            name, _, value = one.strip().partition("=")
            adds = adds or name.lower() in ("restoresources", "restoreadditionalprojectsources")
            files += [_value(value)] if name.lower() == "restoreconfigfile" else []
    return adds, [f for f in files if f]


OPTIONS = {"maven": maven_options, "gradle": gradle_options, "nuget": nuget_options}
