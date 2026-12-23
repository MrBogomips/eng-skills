"""The many ways a Gradle build can write the same thing: blocks, calls, scripts it applies, names it gives to build files."""

from __future__ import annotations

import re

from sec_common import Finding
from supply_text import Block, Script, short

DEPENDENCIES, REPOSITORIES = (rf"(?:{word}|get{word.capitalize()}\(\))" for word in ("dependencies", "repositories"))
DOT = r"\s*\??\.\s*"
OUTSIDE = re.compile(r"\b(?:(force|useModule|useTarget|mavenBom)|(useVersion)"
                     rf"|{DEPENDENCIES}{DOT}(add|create|\w*(?:mplementation|pi|nly|lasspath|rocessor)))\b\s*(?=[(\"'\w])")
REPOSITORY = re.compile(rf"(?<![\w.])((?:\w+(?:\([^()\n]*\))?{DOT})*){REPOSITORIES}{DOT}(maven|ivy|flatDir|exclusiveContent|add(?:First|Last|All)?"
                        r"|mavenCentral|google|gradlePluginPortal|jcenter|mavenLocal)\b")
APPLY = re.compile(r"\bapply\s*(?:\(\s*|\{[^{}]*?)?\bfrom\b\s*[:=(]?\s*")
APPLY_MORE = re.compile(r"""\bapply\s*\(\s*mapOf\s*\([^{}()]*?["']from["']\s*to\s*|\bapply\s*\(?\s*\[?\s*(?!from\b)\w+\s*[:=][^\n{}]*?[,(]\s*from\s*[:=]\s*"""
                        r"""|\bapply\s*\(\s*\[\s*from\s*:\s*|\bapply\b[^\n{}]*?["']from["']\s*:\s*""")
ASSIGNED_CALL = re.compile(r"""[A-Za-z_][\w.]*(?=\s*[({"'])|["'](?=\s*\()""")            # a name, or a string, that is called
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


def names_before(path: str) -> list[str]:
    """The names in `project(":a").buildscript.`, without what their brackets hold."""
    return re.findall(r"\w+", re.sub(r"\([^()]*\)", "", path))


def other_build_files(script: Script) -> list[Finding]:
    """Build files the settings give another name, which the reader does not take for one."""
    places = [(m.start(), m.end()) for m in BUILD_FILE.finditer(script.mask) if m.group(1) or not SAME_KIND.match(script.code, m.end())]
    places += [(m.start(), m.end()) for m in BUILD_FILE_QUOTED.finditer(script.code)]
    out = []
    for start, end in places:
        shown = short(script.code[start:end] + script.code[end:].split("\n")[0].split(";")[0])
        out += [Finding(rule, script.where(start), f"build file not read: {shown}", "give the build file a name that ends in .gradle or .gradle.kts",
                        shown) for rule in ("SEC-S1", "SEC-S2")]
    return out
