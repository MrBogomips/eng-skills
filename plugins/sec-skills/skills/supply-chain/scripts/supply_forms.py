"""The many ways a Gradle build can write the same thing: blocks, calls, scripts it applies, names it gives to build files."""

from __future__ import annotations

import re
from typing import Iterator

from sec_common import Finding
from supply_model import folder_of, joined
from supply_text import Block, Script, short, strings, without_strings

DEPENDENCIES, REPOSITORIES = (rf"(?:{word}|get{word.capitalize()}\(\))" for word in ("dependencies", "repositories"))
DOT = r"\s*\??\.\s*"
OUTSIDE = re.compile(r"\b(?:(force|useModule|useTarget|mavenBom)|(useVersion)"
                     rf"|{DEPENDENCIES}{DOT}(add|create|\w*(?:mplementation|pi|nly|lasspath|rocessor)))\b\s*(?=[(\"'\w])")
REPOSITORY = re.compile(rf"(?<!\w){REPOSITORIES}{DOT}(maven|ivy|flatDir|exclusiveContent|add(?:First|Last|All)?|mavenCentral|google"
                        r"|gradlePluginPortal|jcenter|mavenLocal)\b")
BEFORE = re.compile(rf"((?:\w+(?:<[^<>\n]*>)?(?:\([^()\n]*\))?{DOT})+)$")
FROM = re.compile(r"\bfrom\b\s*[:=(]?\s*")
PUBLICATION = re.compile(r"<MavenPublication>\([^()\n]*\)\s*\.\s*$")          # `create<MavenPublication>("m").apply { from(components["java"]) }`
COMPONENTS = re.compile(r"\s*components\[")
UPLOADS = {"publishing", "uploadArchives", "publications", "nexusPublishing"}
PROJECTS = {"project", "rootProject", "allprojects", "subprojects", "buildscript", "configure", "with",
            "getProject", "getRootProject", "getAllprojects", "getSubprojects", "beforeProject", "afterProject", "dependencyResolutionManagement"}
PUBLISHING = re.compile(r"(?:\w+\.)*(?:configure|the|getByType|withType)\s*[<(]\s*[\w.]*\bPublishingExtension(?:::class(?:\.java)?)?\s*[>)]"
                        rf"\s*(?:\([^()]*\))?\s*\(?(?:{DOT}(?:apply\s*\(?|{REPOSITORIES}.*)?)?", re.DOTALL)
QUOTED_FROM = re.compile(r"""["']from["']\s*(?::|to\b)\s*""")
ASSIGNED_CALL = re.compile(r"""(?<![\w.])[A-Za-z_][\w.]*(?=\s*[({"'])|["'](?=\s*\()""")            # a name, or a string, that is called
ADDING = re.compile(r"\b(?:\w*(?:mplementation|[aA]pi|Only|lasspath|rocessor)|add)\b[ \t]*[(\"']")
READ_CALLS = {"platform", "enforcedPlatform", "testFixtures", "project", "files", "fileTree", "kotlin", "get", "property", "findProperty",
              "hasProperty", "getProperty", "gradleProperty", "environmentVariable", "systemProperty", "getOrElse", "getOrNull", "orElse",
              "listOf", "setOf", "mapOf", "arrayOf", "arrayListOf", "mutableListOf", "to", "if", "else", "when", "toString", "trim", "toBoolean",
              "toInteger", "toInt", "equals", "contains", "startsWith", "endsWith", "split", "replace", "extra", "getenv", "of", "file"}
WRITTEN = r"""(?:["'][^"'\n]*["']|[\w.]+(?:\(\))?)"""
BUILD_FILE = re.compile(r"\b(?:buildFileName\s*(\+)?=(?!=)|setBuildFileName\b\s*\(?|buildFile\s*=(?!=))\s*")
BUILD_FILE_QUOTED = re.compile(r"""["'](?:buildFileName|buildFile)["']\s*[=,)\]]""")
SAME_KIND = re.compile(rf"""(?:{WRITTEN}\s*\+\s*)*["'][^"'\n]*\.gradle(?:\.kts)?["']\s*\)*\s*\}}*\s*(?:;|\n(?!\s*\??\.)|$)""")


def is_block_of(block: Block, word: str) -> bool:
    """`dependencies { }`, and the same block as `project(":a").dependencies { }`, `dependencies.with { }` or `with(dependencies) { }`."""
    getter = rf"(?:\b{word}|\bget{word.capitalize()}\(\))"
    return block.name.rsplit(".", 1)[-1] == word or bool(re.search(
        rf"\){DOT}{getter}\s*\(?\s*$|{getter}{DOT}(?:with|apply|run|also|let|tap|configure)\s*\(?\s*$"
        rf"|\b(?:with|run|apply|configure)\s*\(\s*(?:\w+\.)*{getter}\s*\)\s*$", block.header))


def is_upload(block: Block, before: str = "") -> bool:
    """Whether what is here is where the build publishes, not where a project takes its packages from: the nearest name says it."""
    texts = [(before, set(re.findall(r"\w+", re.sub(r"\([^()]*\)", "", before))))]
    while block.parent is not None:
        texts.append((without_strings(block.header), set(block.name.split("."))))
        block = block.parent
    for text, names in texts:
        if UPLOADS & names or PUBLISHING.fullmatch(text):
            return True
        if PROJECTS & names:
            return False
    return False


def repositories_one_by_one(mask: str) -> Iterator[tuple[re.Match, str]]:
    """Each `repositories.maven`, and the names before it, as in `project(":a").buildscript.`."""
    for match in REPOSITORY.finditer(mask):
        before = BEFORE.search(mask[max(match.start() - 200, 0):match.start()])
        yield match, before.group(1) if before else ""


def applied_scripts(script: Script) -> Iterator[tuple[int, int]]:
    """Where a build applies another script, and where the name of that script starts: `apply from:`, in any of its forms."""
    mask, applies = script.mask, [(m.start(), m.end()) for m in re.finditer(r"\bapply\b", script.mask)]
    for (start, at), (limit, _) in zip(applies, [*applies[1:], (len(mask), 0)]):
        opening = re.compile(r"\s*\{").match(mask, at, limit)
        body, end, depth = opening.end() if opening else at, limit, 0
        for step in re.compile(r"[\n;()\[\]{}]").finditer(mask, body, limit):
            ch = step.group(0)
            depth += (ch in "([") - (ch in ")]")
            ended = ch in "\n;" and not opening and depth == 0 and not mask[at:step.start()].rstrip().endswith((",", ":"))
            if ch in "{}" or depth < 0 or ended:
                end = step.start()
                break
        yield from ((start, m.end()) for m in FROM.finditer(mask, body, end)
                   if not (COMPONENTS.match(mask, m.end()) and PUBLICATION.search(mask[max(start - 200, 0):start])))
        yield from ((start, m.end()) for m in QUOTED_FROM.finditer(script.code, body, end) if mask[m.start()] != " ")


def _held(script: Script, at: int, builds: list[str]) -> bool:
    """Whether the name given here is that of a build file: one the project holds, when it is written whole."""
    kind = SAME_KIND.match(script.code, at)
    if not kind:
        return False
    parts = [text for _, text in strings(kind.group(0))]
    if any(".." in text.split("/") for text in parts) or script.code[at] in "\"'" and re.match(r"[/\\]|\w:", parts[0]):
        return False
    if len(parts) > 1 or "$" in parts[0] or script.code[at] not in "\"'":
        return True                                 # one name for each project: `"${it.name}.gradle"`
    return any(b == joined(folder_of(script.name), parts[0]) or b.endswith(f"/{joined('', parts[0])}") for b in builds)


def other_build_files(script: Script, builds: list[str]) -> list[Finding]:
    """Build files the settings give another name, which the reader does not take for one or the project does not hold."""
    places = [(m.start(), m.end()) for m in BUILD_FILE.finditer(script.mask) if m.group(1) or not _held(script, m.end(), builds)]
    places += [(m.start(), m.end()) for m in BUILD_FILE_QUOTED.finditer(script.code)]
    out = []
    for start, end in places:
        shown = short(script.code[start:end] + script.code[end:].split("\n")[0].split(";")[0])
        out += [Finding(rule, script.where(start), f"build file not read: {shown}", "name a build file the project holds, ending in .gradle or .gradle.kts",
                        shown) for rule in ("SEC-S1", "SEC-S2")]
    return out
