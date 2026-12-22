"""Reads the operations of a Spring project: mappings, method security, filter chain rules and tests."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from access_model import (PERMISSION, PUBLIC, ROLES, SIGNED_IN, UNKNOWN, UNREAD_FIX, Declaration, Operation, Reading,
                          RefusalTest, roles_value, settle)
from access_dotnet import join_route, tag_value
from sec_source import (IDENTIFIER, Constants, Mark, Source, TypeDecl, close_of, marks_before, methods, split_top, types)

MAPPINGS = {"GetMapping": "GET", "PostMapping": "POST", "PutMapping": "PUT", "DeleteMapping": "DELETE",
            "PatchMapping": "PATCH", "RequestMapping": None}
SECURITY = {"PreAuthorize", "Secured", "RolesAllowed", "PermitAll", "DenyAll"}
RULES = {"permitAll", "denyAll", "authenticated", "fullyAuthenticated", "hasAuthority", "hasAnyAuthority", "hasRole",
         "hasAnyRole", "access", "anonymous", "rememberMe"}
FRAMEWORK_ONLY = "\0"      # static resources and management endpoints: no operation of the project matches
DENIED = "nobody"           # denyAll: the operation answers no one
REFUSED = r"\bisForbidden\b|\bFORBIDDEN\b|\b403\b|AccessDeniedException|AuthorizationDeniedException"
REFUSED_SIGNED_OUT = r"\bisUnauthorized\b|\bUNAUTHORIZED\b|\b401\b"
UNREAD = {
    "RouterFunction": "functional routes",
    "RepositoryRestResource": "operations Spring Data REST generates",
    "ServerEndpoint": "WebSocket endpoints",
    "GrpcService": "gRPC operations",
    "MessageMapping": "message operations",
    "QueryMapping": "GraphQL operations",
    "MutationMapping": "GraphQL operations",
}


@dataclass
class Rule:
    """One line of authorizeHttpRequests: what it matches and what it asks."""
    verb: str | None
    patterns: list | None       # None: the matcher was not resolved, it may match anything
    declaration: Declaration
    exact: bool = False


@dataclass
class Chain:
    where: str
    rules: list = field(default_factory=list)


def spel(expression: str, markers: set) -> tuple[str, str]:
    """(kind, value) of a method security expression; unknown when any part of it is not understood."""
    parts = _split_words(expression.strip(), (" or ", "||"))
    if len(parts) > 1:
        return _combine([spel(p, markers) for p in parts], " | ")
    parts = _split_words(expression.strip(), (" and ", "&&"))
    if len(parts) > 1:
        return _combine([spel(p, markers) for p in parts], " + ")
    text = expression.strip()
    if text.startswith("(") and text.endswith(")"):
        return spel(text[1:-1], markers)
    if text in ("permitAll", "permitAll()"):
        return PUBLIC, ""
    if text in ("denyAll", "denyAll()"):
        return PERMISSION, DENIED
    if text in ("isAuthenticated()", "isFullyAuthenticated()"):
        return SIGNED_IN, ""
    call = re.fullmatch(r"@?(?:\w+\.)?(\w+)\((.*)\)", text, re.DOTALL)
    if not call:
        return UNKNOWN, text
    quoted = r"""'([^']*)'|"([^"]*)\""""
    literals = [one or two for one, two in re.findall(quoted, call.group(2))]
    only_literals = literals and not re.sub(quoted, "", call.group(2)).strip(" ,\n\t{}")
    if call.group(1) in ("hasAuthority", "hasAnyAuthority") and only_literals:
        return authorities(literals)
    if call.group(1) in ("hasRole", "hasAnyRole") and only_literals:
        return ROLES, roles_value([r[5:] if r.startswith("ROLE_") else r for r in literals])
    if (call.group(1) == "hasPermission" or call.group(1) in markers) and literals:
        return PERMISSION, literals[-1]
    return UNKNOWN, text


def authorities(values: list[str]) -> tuple[str, str]:
    """Spring keeps roles among the authorities, with a prefix."""
    if all(v.startswith("ROLE_") for v in values):
        return ROLES, roles_value([v[5:] for v in values])
    return PERMISSION, " | ".join(values)


def _split_words(text: str, words: tuple) -> list[str]:
    parts, depth, begin, i = [], 0, 0, 0
    while i < len(text):
        depth += (text[i] == "(") - (text[i] == ")")
        word = next((w for w in words if depth == 0 and text.startswith(w, i)), None)
        if word:
            parts.append(text[begin:i])
            i += len(word)
            begin = i
        else:
            i += 1
    return parts + [text[begin:]]


def _combine(parts: list[tuple[str, str]], joiner: str) -> tuple[str, str]:
    kinds = {k for k, _ in parts}
    if joiner == " + ":             # a condition besides the permission narrows it: the permission still holds
        asked = [v for k, v in parts if k in (PERMISSION, ROLES)]
        if asked:
            return PERMISSION, " + ".join(f"({v})" if " | " in v else v for v in asked)
        return (UNKNOWN, " and ".join(v for k, v in parts if k == UNKNOWN)) if UNKNOWN in kinds else (SIGNED_IN, "")
    if PUBLIC in kinds:
        return PUBLIC, ""
    if UNKNOWN in kinds:
        return UNKNOWN, " or ".join(v for k, v in parts if k == UNKNOWN)
    return (SIGNED_IN, "") if SIGNED_IN in kinds else (PERMISSION, " | ".join(v for _, v in parts))


def matches(pattern: str, path: str) -> bool:
    """Whether a path pattern of the filter chain covers an operation's route."""
    wanted, given = pattern.strip("/").split("/"), path.strip("/").split("/")

    def walk(i: int, j: int) -> bool:
        if i == len(wanted):
            return j == len(given)
        if wanted[i] == "**" or re.fullmatch(r"\{\*\w+\}", wanted[i]):
            return any(walk(i + 1, k) for k in range(j, len(given) + 1))
        if j == len(given):
            return False
        segment = re.sub(r"\\\*", "[^/]*", re.escape(re.sub(r"\{[^}]*\}", "*", wanted[i])))
        same = wanted[i] == given[j] or (not (given[j].startswith("{") and "*" not in segment)
                                         and re.fullmatch(segment, given[j]) is not None)
        return same and walk(i + 1, j + 1)

    return walk(0, 0)


class JavaReader:
    def __init__(self, sources: list[Source], tests: list[Source], markers: list[str], tag: str, assertions: list[str]):
        self.sources, self.tests, self.markers, self.tag = sources, tests, set(markers), tag
        self.refused = "|".join([REFUSED] + [re.escape(a) for a in assertions])
        self.types = [d for s in sources for d in types(s)]
        self.by_name: dict[str, list[TypeDecl]] = {}
        for decl in self.types:
            self.by_name.setdefault(decl.name, []).append(decl)
        self.constants = Constants(sources, self.types)
        self.reading = Reading("Spring", files=len(sources), test_files=len(tests))
        self.enabled = self._enabled()
        self.composed = self._composed()

    def read(self) -> Reading:
        self.chains = [c for s in self.sources for c in self._chains(s)]
        if len(self.chains) > 1:
            self.reading.notes.append("more than one filter chain (" + ", ".join(c.where for c in self.chains) + "): which "
                                      "one covers an operation is not read, so only declarations on the operation count")
        for decl in self.types:
            names = {m.name for m in marks_before(decl.source, decl.start)}
            if names & {"RestController", "Controller"} and decl.kind != "@interface":
                self._controller(decl)
        self._unread()
        self._tests()
        return self.reading

    # ---------------------------------------------------------------- method security

    def _enabled(self) -> set:
        """The annotations the project switches on: without the switch Spring ignores them."""
        on = set()
        for source in self.sources:
            for match in re.finditer(r"@\s*(EnableMethodSecurity|EnableGlobalMethodSecurity|EnableReactiveMethodSecurity)\s*(\([^)]*\))?", source.code):
                args = match.group(2) or ""
                default = match.group(1) != "EnableGlobalMethodSecurity"
                for key, names, value in (("prePostEnabled", {"PreAuthorize"}, default), ("securedEnabled", {"Secured"}, False),
                                          ("jsr250Enabled", {"RolesAllowed", "PermitAll", "DenyAll"}, False)):
                    written = re.search(rf"{key}\s*=\s*(true|false)", args)
                    if (written.group(1) == "true") if written else value:
                        on |= names
        return on

    def _composed(self) -> dict:
        """Annotations of the project that carry a security annotation: name to that annotation."""
        out = {}
        for decl in self.types:
            if decl.kind == "@interface":
                for mark in marks_before(decl.source, decl.start):
                    if mark.name in SECURITY:
                        out[decl.name] = mark
        return out

    def _declared(self, marks: list[Mark], inherited: bool) -> tuple[list[Declaration], str]:
        """(declarations, name of a security annotation that has no effect or empty)."""
        out, off = [], ""
        for mark in marks:
            where = mark.source.at(mark.start)
            real = self.composed.get(mark.name, mark)
            if mark.name in self.markers:
                values = [self.constants.evaluate(mark.source, a, b, self._owner(mark)) or self._member(mark, a, b)
                          for _, a, b in mark.spans()]
                out += [Declaration(PERMISSION, v, where, inherited) if v else Declaration(UNKNOWN, mark.raw(), where, inherited)
                        for v in values] or [Declaration(UNKNOWN, mark.name, where, inherited)]
            elif real.name in SECURITY:
                if real.name not in self.enabled:
                    off = real.name
                    continue
                kind, value = self._security(real)
                if kind == SIGNED_IN and real is not mark:
                    kind, value = PERMISSION, mark.name     # an annotation of the project names the intention
                    self.reading.grants[value] = (["*"], where)
                out.append(Declaration(kind, value, where, inherited))
        return out, off

    @staticmethod
    def _member(mark: Mark, a: int, b: int) -> str | None:
        chain = re.fullmatch(rf"(?:{IDENTIFIER}\s*\.\s*)+{IDENTIFIER}", mark.source.code[a:b])
        return ".".join(re.findall(IDENTIFIER, chain.group(0))[-2:]) if chain else None

    def _owner(self, mark: Mark) -> str:
        inside = [d for d in self.types if d.source is mark.source and d.body[0] <= mark.start < d.body[1]]
        if inside:
            return max(inside, key=lambda d: d.body[0]).name
        after = [d for d in self.types if d.source is mark.source and d.start > mark.start]
        return min(after, key=lambda d: d.start).name if after else ""

    def _security(self, mark: Mark) -> tuple[str, str]:
        if mark.name == "PermitAll":
            return PUBLIC, ""
        if mark.name == "DenyAll":
            return PERMISSION, DENIED
        values = self._strings(mark, ("value",))
        if not values or None in values:
            return UNKNOWN, mark.raw()
        if mark.name == "PreAuthorize":
            return spel(values[0], self.markers)
        return ROLES, roles_value([v[5:] if v.startswith("ROLE_") else v for v in values])

    def _strings(self, mark: Mark, keys: tuple) -> list:
        """Values of an annotation attribute that holds a string or an array of strings; empty when it is absent."""
        out = []
        for name, a, b in mark.spans():
            if name is None or name in keys:
                inner = [(a, b)]
                if mark.source.code[a] == "{":
                    inner = split_top(mark.source.code, a + 1, close_of(mark.source.code, a))
                out += [self.constants.evaluate(mark.source, x, y, self._owner(mark)) for x, y in inner]
        return out

    # ---------------------------------------------------------------- filter chain

    def _chains(self, source: Source) -> list[Chain]:
        out: dict[int, Chain] = {}
        for match in re.finditer(r"\.\s*(authorizeHttpRequests|authorizeRequests|authorizeExchange)\s*\(", source.code):
            end = close_of(source.code, match.end() - 1)
            if source.code[match.end():end].strip() == "":      # the older form chains the rules after the call
                end = source.code.find(";", end)
            chain = self._chain_of(source, match.start(), out)
            owner = max((d for d in self.types if d.source is source and d.body[0] <= match.start() < d.body[1]),
                        key=lambda d: d.body[0], default=None)
            for rule in re.finditer(r"\.\s*(requestMatchers|antMatchers|mvcMatchers|pathMatchers|securityMatchers|regexMatchers|"
                                    r"anyRequest|anyExchange)\s*\(", source.code[match.end():end]):
                begin = match.end() + rule.end() - 1
                close = close_of(source.code, begin)
                asked = re.compile(r"\s*\.\s*(\w+)\s*\(").match(source.code, close + 1)
                if asked and asked.group(1) in RULES:
                    chain.rules.append(self._rule(source, rule.group(1), (begin + 1, close), asked, owner.name if owner else ""))
        return list(out.values())

    @staticmethod
    def _chain_of(source: Source, index: int, chains: dict) -> Chain:
        """The chain of the method that builds it: rules added in several calls of one method are one chain."""
        beans = [m.start() for m in re.finditer(r"\bSecurity(?:Web)?FilterChain\s+\w+\s*\(|\bvoid\s+configure\s*\(", source.code[:index])]
        return chains.setdefault(beans[-1] if beans else index, Chain(source.at(index)))

    def _rule(self, source: Source, matcher: str, args: tuple[int, int], asked: re.Match, owner: str) -> Rule:
        where = source.at(args[0])
        verb, patterns = None, []
        for a, b in split_top(source.code, *args):
            method = re.fullmatch(r"(?:HttpMethod\s*\.\s*)?(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)", source.code[a:b])
            if method:
                verb = method.group(1)
                continue
            if re.match(r"(?:PathRequest|EndpointRequest|DispatcherType)\s*\.", source.code[a:b]):
                patterns.append(FRAMEWORK_ONLY)
                continue
            values = self._patterns(source, a, b, owner)
            if values is None or matcher == "regexMatchers":
                patterns = None
                break
            patterns += values
        if matcher in ("anyRequest", "anyExchange") or (patterns == [] and verb):
            patterns = ["/**"]
        rule = asked.group(1)
        span = (asked.end(), close_of(source.code, asked.end() - 1))
        values = [self.constants.evaluate(source, a, b, owner) for a, b in split_top(source.code, *span)]
        if rule == "permitAll":
            kind, value = PUBLIC, ""
        elif rule == "denyAll":
            kind, value = PERMISSION, DENIED
        elif rule in ("authenticated", "fullyAuthenticated"):
            kind, value = SIGNED_IN, ""
        elif rule in ("hasAuthority", "hasAnyAuthority") and values and None not in values:
            kind, value = authorities(values)
        elif rule in ("hasRole", "hasAnyRole") and values and None not in values:
            kind, value = ROLES, roles_value(values)
        else:
            kind, value = UNKNOWN, f"{rule}({source.text[span[0]:span[1]].strip()})"
        exact = patterns is not None and not any(re.search(r"[*{?]", p) for p in patterns)
        return Rule(verb, patterns, Declaration(kind, value, where, inherited=not exact), exact)

    def _patterns(self, source: Source, a: int, b: int, owner: str) -> list | None:
        """Path patterns of one matcher argument: a string, an array written in the file, or a matcher built on one."""
        value = self.constants.evaluate(source, a, b, owner)
        if value is not None:
            return [value]
        if re.fullmatch(IDENTIFIER, source.code[a:b]):
            return self.constants.array(source, source.code[a:b])
        built = re.search(r"\b(?:antMatcher|pathPattern|pattern|matcher)\s*\(([^()]*)\)$", source.code[a:b])
        if not built:
            return None
        spans = split_top(source.code, a + built.start(1), a + built.end(1))
        inner = [self.constants.evaluate(source, x, y, owner) for x, y in spans]
        return inner if len(inner) == 1 and None not in inner else None

    def _from_chain(self, verb: str, path: str) -> list[Declaration]:
        if len(self.chains) != 1:
            return []
        for rule in self.chains[0].rules:
            if rule.verb and rule.verb != verb:
                continue
            if rule.patterns is None:
                return [Declaration(UNKNOWN, f"matcher at {rule.declaration.where}", rule.declaration.where, True)]
            if any(matches(p, path) for p in rule.patterns):
                return [rule.declaration]
        return []

    # ---------------------------------------------------------------- controllers

    def _controller(self, decl: TypeDecl) -> None:
        lineage, missing = self._lineage(decl)
        marks = [m for d in lineage for m in marks_before(d.source, d.start)]
        prefixes = next((self._strings(m, ("value", "path")) for m in marks if m.name == "RequestMapping"), None) or [""]
        shared, shared_off = self._declared(marks, inherited=True)
        done = set()
        for part in lineage:
            for method in methods(part):
                mappings = [m for m in method.marks if m.name in MAPPINGS]
                if not mappings or method.name in done:
                    continue
                done.add(method.name)
                own = next((m for m in methods(decl) if m.name == method.name), method)
                found, off = self._declared(own.marks, inherited=False)
                if own is not method and not found:
                    found, off = self._declared(method.marks, inherited=False)
                # an annotation on the method replaces the one on the class
                self._operations(mappings[0], prefixes, own, found or shared, off or ("" if found else shared_off))
        for name in missing:
            self.reading.operations.append(Operation(
                f"{decl.name} through {name} (not read)", decl.source.at(decl.start), UNKNOWN,
                f"{name} is not in the sources read: operations it maps are not listed", UNREAD_FIX))

    def _lineage(self, decl: TypeDecl) -> tuple[list[TypeDecl], list[str]]:
        """The class with its interfaces and base classes in the project, and the names of API types not found there."""
        out, queue, missing = [], [decl], []
        while queue:
            current = queue.pop(0)
            if current in out:
                continue
            out.append(current)
            for base in current.bases:
                known = self.by_name.get(base, [])
                queue += known[:1]
                if not known and re.search(r"(Api|Operations|Resource|Controller|Endpoints?)$", base):
                    missing.append(base)
        return out, missing

    def _operations(self, mapping: Mark, prefixes: list, method, declared: list[Declaration], off: str) -> None:
        source, verb = method.source, MAPPINGS[mapping.name]
        verbs = [verb] if verb else sorted(set(re.findall(r"\b(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\b", mapping.raw()))) or ["ANY"]
        routes = self._strings(mapping, ("value", "path")) or [""]
        for name in verbs:
            for prefix in prefixes:
                for route in routes:
                    resolved = prefix is not None and route is not None
                    path = join_route(prefix, route) if resolved else f"/(route not resolved: {mapping.raw()[:60]})"
                    chain = self._from_chain(name, path) if resolved else []
                    operation = settle(f"{name} {path}", source.at(method.start), self._merge(declared, chain),
                                       "declares nothing that works" if off else "")
                    if off:         # also when a rule of the chain covers it: the reader of the code believes the annotation
                        ignored = f"@{off} has no effect, the project does not switch it on"
                        operation.problem = f"{operation.problem}; {ignored}" if operation.problem else ignored
                        operation.fix = "switch the annotation on, or replace it"
                    self.reading.operations.append(operation)

    @staticmethod
    def _merge(method: list[Declaration], chain: list[Declaration]) -> list[Declaration]:
        """Both must let a request through: a public rule of one never widens what the other asks."""
        chain_asks = [d for d in chain if d.kind != PUBLIC]
        method_asks = [d for d in method if d.kind != PUBLIC]
        if method_asks:
            return method_asks + [d for d in chain_asks if d.kind != SIGNED_IN]
        return chain_asks if method and chain_asks else (method or chain)

    # ---------------------------------------------------------------- what is not read, tests

    def _unread(self) -> None:
        for source in self.sources:
            for word, what in UNREAD.items():
                match = re.search(rf"(?:@{word}\b|\b{word}\s*<)", source.code)
                if match:
                    self.reading.operations.append(Operation(f"{what} in {source.rel} (not read)", source.at(match.start()),
                                                             UNKNOWN, f"{what}: this version does not read them", UNREAD_FIX))

    def _tests(self) -> None:
        decls = [d for s in self.tests for d in types(s)]
        constants = Constants(self.sources + self.tests, self.types + decls)
        for decl in decls:
            for method in methods(decl):
                for mark in method.marks:
                    value = tag_value(mark, constants, decl.name, self.tag) if mark.name == "Tag" else False
                    if value is not False:
                        body = method.source.code[method.body[0]:method.body[1]]
                        everyone = self.reading.grants.get(value, (None,))[0] == ["*"]
                        pattern = f"{self.refused}|{REFUSED_SIGNED_OUT}" if everyone else self.refused
                        skipped = any(m.name in ("Disabled", "Ignore") for m in method.marks)
                        self.reading.tests.append(RefusalTest(value, method.source.at(method.start),
                                                              bool(re.search(pattern, body)), skipped))
