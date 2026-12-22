"""Reads the operations of a Spring project: mappings, method security, filter chain rules and tests."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from access_model import (PERMISSION, PUBLIC, ROLES, SIGNED_IN, UNKNOWN, UNREAD_FIX, Declaration, Operation, Reading,
                          RefusalTest, roles_value, settle)
from access_dotnet import _calls_after, tag_value
from sec_source import (IDENTIFIER, Constants, Mark, Source, TypeDecl, TypeIndex, close_of, enclosing, marks_before, methods,
                        split_top, types)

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
    "HttpExchange": "operations declared with @HttpExchange",
    "WebServlet": "servlets",
    "Endpoint": "management endpoints of the project",
    "ApplicationPath": "JAX-RS operations",
    "Path": "JAX-RS operations",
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
    covers: list | None = field(default_factory=lambda: ["/**"])       # its securityMatcher; None: not resolved


def spel(expression: str, markers: set) -> tuple[str, str]:
    """(kind, value) of a method security expression; unknown when any part of it is not understood."""
    parts = _split_words(expression.strip(), r"\s+or\s+|(?<=\))or\s+|\s*\|\|\s*")
    if len(parts) > 1:
        return _combine([spel(p, markers) for p in parts], " | ")
    parts = _split_words(expression.strip(), r"\s+and\s+|(?<=\))and\s+|\s*&&\s*")
    if len(parts) > 1:
        return _combine([spel(p, markers) for p in parts], " + ")
    text = expression.strip()
    if text.startswith("(") and _closes_last(text, 0):
        return spel(text[1:-1], markers)
    if text in ("permitAll", "permitAll()"):
        return PUBLIC, ""
    if text in ("denyAll", "denyAll()"):
        return PERMISSION, DENIED
    if text in ("isAuthenticated()", "isFullyAuthenticated()"):
        return SIGNED_IN, ""
    call = re.fullmatch(r"@?(?:\w+\.)?(\w+)\((.*)\)", text, re.DOTALL)
    if not call or not _closes_last(text, call.start(2) - 1):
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


def _unquoted(text: str) -> str:
    """The expression with the content of its strings blanked, offsets kept."""
    return re.sub(r"""'[^']*'|"[^"]*\"""", lambda m: "'" + " " * (len(m.group(0)) - 2) + "'", text)


def _closes_last(text: str, start: int) -> bool:
    return close_of(_unquoted(text), start) == len(text) - 1


def _split_words(text: str, words: str) -> list[str]:
    plain, parts, depth, begin, i = _unquoted(text), [], 0, 0, 0
    pattern = re.compile(words, re.IGNORECASE)
    while i < len(plain):
        word = pattern.match(plain, i) if depth == 0 else None
        if word:
            parts.append(text[begin:i])
            i = begin = word.end()
        else:
            depth += (plain[i] == "(") - (plain[i] == ")")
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
    return (SIGNED_IN, "") if SIGNED_IN in kinds else (PERMISSION, " | ".join(f"({v})" if " + " in v else v for _, v in parts))


def join_route(prefix: str, route: str) -> str:
    """Spring tells `/reports` from `/reports/`: a slash written at the end stays."""
    parts = [p for p in (prefix.strip("/"), route.strip("/")) if p]
    last = route or prefix
    return "/" + "/".join(parts) + ("/" if parts and last.endswith("/") else "")


def matches(pattern: str, path: str) -> bool:
    """Whether a path pattern of the filter chain covers an operation's route."""
    wanted, given = pattern.lstrip("/").split("/"), path.lstrip("/").split("/")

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
        self.index = TypeIndex(self.types)
        self.seen: set = set()          # the types whose mappings were read, by identity
        self.stereotypes = {"RestController", "Controller"} | self._annotations({"RestController", "Controller"})
        self.shortcuts = self._annotations(set(MAPPINGS))
        self.constants = Constants(sources, self.types)
        self.reading = Reading("Spring", files=len(sources), test_files=len(tests))
        self.enabled = self._enabled()
        self.composed = self._composed()

    def read(self) -> Reading:
        self.prefixed = any(re.search(r"\baddPathPrefix\s*\(", s.code) for s in self.sources)
        if self.prefixed:
            self.reading.notes.append("the configuration adds a prefix to routes (addPathPrefix): they are listed without it")
        self.chains = [c for s in self.sources for c in self._chains(s)]
        self.ignored = [r for s in self.sources for r in self._ignored(s)]
        if len(self.chains) > 1:
            self.reading.notes.append("more than one filter chain (" + ", ".join(c.where for c in self.chains) + "): which "
                                      "one covers an operation is not read, so only declarations on the operation count")
        for decl in self.types:
            names = {m.name for m in marks_before(decl.source, decl.start)}
            if names & self.stereotypes and decl.kind != "@interface":
                self._controller(decl)
        self._not_attributed()
        self._unread()
        self._tests()
        return self.reading

    def _annotations(self, wanted: set) -> set:
        """Annotations of the project built on the wanted ones, at any distance."""
        out: set = set()
        while True:
            found = {d.name for d in self.types if d.kind == "@interface"
                     and {m.name for m in marks_before(d.source, d.start)} & (wanted | out)}
            if found <= out:
                return out
            out |= found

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
                        for v in values] or [Declaration(PERMISSION, mark.name, where, inherited)]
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
            found = self._handed_over(source, match.end(), end)
            for rule in re.finditer(r"\.\s*(requestMatchers|antMatchers|mvcMatchers|pathMatchers|securityMatchers|regexMatchers|"
                                    r"anyRequest|anyExchange)\s*\(", source.code[match.end():end]):
                begin = match.end() + rule.end() - 1
                close = close_of(source.code, begin)
                asked = re.compile(r"\s*\.\s*(\w+)\s*\(").match(source.code, close + 1)
                found.append((begin, self._rule(source, rule.group(1), (begin + 1, close), asked, owner.name if owner else "")))
            chain.rules += [r for _, r in sorted(found, key=lambda f: f[0])]
        return list(out.values())

    @staticmethod
    def _handed_over(source: Source, start: int, end: int) -> list[tuple[int, Rule]]:
        """Places where the rules are written elsewhere, by a method that receives the registry: any rule may be there."""
        code = source.code
        lambda_ = re.compile(rf"\s*\(?\s*({IDENTIFIER})\s*\)?\s*->").match(code, start, end)
        if lambda_:
            places = [m.start(1) for m in re.compile(rf"[(,]\s*({lambda_.group(1)})\s*(?=[,)])").finditer(code, lambda_.end(), end)]
        else:
            places = [start] if re.compile(r"\s*(?!Customizer\b)[\w.]+(?:::\w+)?\s*$").match(code, start, end) else []
        return [(p, Rule(None, None, Declaration(UNKNOWN, "", source.at(p), True))) for p in places]

    def _chain_of(self, source: Source, index: int, chains: dict) -> Chain:
        """The chain of the method that builds it: rules added in several calls of one method are one chain."""
        beans = [m for m in re.finditer(r"\bSecurity(?:Web)?FilterChain\s+\w+\s*\(|\bvoid\s+configure\s*\(", source.code[:index])]
        key = beans[-1].start() if beans else index
        if key not in chains:
            chains[key] = Chain(source.at(index))
            begin = source.code.find("{", key) if beans else max(source.code.rfind(";", 0, index), 0)
            end = close_of(source.code, begin) if beans else source.code.find(";", index)
            for match in re.finditer(r"\.\s*(securityMatchers?|antMatcher|mvcMatcher|regexMatcher)\s*\(", source.code[begin:end]):
                before = source.code[:begin + match.start()].rstrip()
                if match.group(1) != "securityMatcher" and before.endswith("AntPathRequestMatcher"):
                    continue
                args = (begin + match.end(), close_of(source.code, begin + match.end() - 1))
                found = [self._patterns(source, a, b, "") for a, b in split_top(source.code, *args)]
                simple = match.group(1) in ("securityMatcher", "antMatcher", "mvcMatcher")
                chains[key].covers = [p for f in found for p in f] if simple and found and None not in found else None
        return chains[key]

    def _ignored(self, source: Source) -> list[Rule]:
        """Paths taken away from every filter chain: anyone reaches them."""
        out = []
        for match in re.finditer(r"\bignoring\s*\(\s*\)", source.code):
            for call in _calls_after(source.code, match.end() - 1):
                rule = self._rule(source, call.name, call.args, None, "")
                rule.declaration = Declaration(PUBLIC, "", rule.declaration.where, inherited=not rule.exact)
                out.append(rule)
        return out

    def _rule(self, source: Source, matcher: str, args: tuple[int, int], asked: re.Match | None, owner: str) -> Rule:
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
        rule = asked.group(1) if asked else "nothing this reader knows"
        span = (asked.end(), close_of(source.code, asked.end() - 1)) if asked else (args[1], args[1])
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
        if "${" in path or self.prefixed:
            rules = self.ignored + [r for c in self.chains for r in c.rules]
            asked = {(r.declaration.kind, r.declaration.value) for r in rules}
            if len(asked) > 1 and len(self.chains) == 1:
                return [Declaration(UNKNOWN, "part of the route is known only from the configuration, and the filter chain "
                                    "treats routes differently", rules[0].declaration.where, True)]
        if verb != "ANY":
            return self._first(verb, path)
        answers = {v: self._first(v, path) for v in ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")}
        if all(a == answers["GET"] for a in answers.values()):
            return answers["GET"]
        return [Declaration(UNKNOWN, "the operation takes any method, and the filter chain treats methods differently",
                            next(d.where for a in answers.values() for d in a), True)]

    def _first(self, verb: str, path: str) -> list[Declaration]:
        """What the first rule that matches asks: the ignored paths, then the chain."""
        rules = list(self.ignored)
        if len(self.chains) == 1:
            chain = self.chains[0]
            if chain.covers is None:
                rules.append(Rule(None, None, Declaration(UNKNOWN, "", chain.where, True)))
            elif any(matches(p, path) for p in chain.covers):
                rules += chain.rules
        for rule in rules:
            if rule.verb and rule.verb != verb:
                continue
            if rule.patterns is None:
                return [Declaration(UNKNOWN, f"matcher at {rule.declaration.where}", rule.declaration.where, True)]
            if any(matches(p, path) for p in rule.patterns):
                own = rule.patterns == [path] and "*" not in path       # the route of the operation, as it is written there
                return [replace(rule.declaration, inherited=False) if own else rule.declaration]
        return []

    # ---------------------------------------------------------------- controllers

    def _controller(self, decl: TypeDecl) -> None:
        lineage, missing = self._lineage(decl)
        marks = [m for d in lineage for m in marks_before(d.source, d.start)]
        prefixes = next((self._strings(m, ("value", "path")) for m in marks if m.name == "RequestMapping"), None) or [""]
        done: list = []
        for part in lineage:
            self.seen.add(id(part))
            for method in methods(part):
                mappings = [m for m in method.marks if m.name in MAPPINGS]
                self.reading.operations += [
                    Operation(f"{m.name} on {decl.name}.{method.name} (not read)", method.source.at(method.start), UNKNOWN,
                              f"@{m.name} is a mapping of the project that this version does not read", UNREAD_FIX)
                    for m in method.marks if m.name in self.shortcuts]
                if not mappings or any(d.replaces(method) for d in done):
                    continue
                own = next((m for p in lineage for m in methods(p) if m.replaces(method)), method)
                done.append(own)
                shared, shared_off = self._of_class(own.owner)
                found, off = self._declared(own.marks, inherited=False)
                if own is not method and not found:
                    found, off = self._declared(method.marks, inherited=False)
                # an annotation on the method replaces the one on the class
                self._operations(mappings[0], prefixes, own, found or shared, off or ("" if found else shared_off))
        for name in missing:
            self.reading.operations.append(Operation(
                f"{decl.name} through {name} (not read)", decl.source.at(decl.start), UNKNOWN,
                f"{name} is not in the sources read, or is the name of several types: operations it maps are not listed", UNREAD_FIX))

    def _of_class(self, decl: TypeDecl) -> tuple[list[Declaration], str]:
        """What the class that declares a method asks, or else the nearest of its bases: they do not add up."""
        ignored = ""
        for part in self._lineage(decl)[0]:
            found, off = self._declared(marks_before(part.source, part.start), inherited=True)
            if found:
                return found, ""
            ignored = ignored or off
        return [], ignored

    def _not_attributed(self) -> None:
        """Every mapping annotation in the sources belongs to an operation that was read, or is a finding."""
        for source in self.sources:
            decls = [d for d in self.types if d.source is source]
            read = {m.start for d in decls for m in marks_before(source, d.start)}
            read |= {m.start for d in decls if id(d) in self.seen for method in methods(d) for m in method.marks}
            for match in re.finditer(rf"@\s*(?:\w+\.)*({'|'.join(MAPPINGS)})\b", source.code):
                decl = enclosing(decls, source, match.start())
                if match.start() in read or not decl or decl.kind in ("interface", "@interface") \
                        or (decl.abstract and id(decl) not in self.seen):
                    continue
                self.reading.operations.append(Operation(
                    f"{match.group(1)} in {decl.name} (not read)", source.at(match.start()), UNKNOWN,
                    "a mapping this reader could not attribute to an operation", UNREAD_FIX))

    def _lineage(self, decl: TypeDecl) -> tuple[list[TypeDecl], list[str]]:
        """The class with its interfaces and base classes in the project, and the names of API types not found there."""
        out, queue, missing = [], [decl], []
        while queue:
            current = queue.pop(0)
            if current in out:
                continue
            out.append(current)
            for base in current.bases:
                known = self.index.resolve(base, current.source, current.scope)
                queue += (known or [])[:1]
                if known is None:
                    missing.append(base)
                elif not known and re.search(r"(Api|Operations|Resource|Controller|Endpoints?)$", base):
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
        if method_asks:         # a rule not resolved can only narrow what the method already asks
            return method_asks + [d for d in chain_asks if d.kind not in (SIGNED_IN, UNKNOWN)]
        return chain_asks if method and chain_asks else (method or chain)

    # ---------------------------------------------------------------- what is not read, tests

    def _unread(self) -> None:
        for source in self.sources:
            for word, what in UNREAD.items():
                match = re.search(rf"(?:@{word}\b|\b{word}\s*<)", source.code)
                if word == "HttpExchange" and match and not re.search(r"@(?:Rest)?Controller\b", "".join(s.code for s in self.sources
                                                                      if re.search(rf"\bimplements\b[^{{]*\b{self._first_type(source)}\b", s.code))):
                    continue        # a client: nothing here exposes it
                if match:
                    self.reading.operations.append(Operation(f"{what} in {source.rel} (not read)", source.at(match.start()),
                                                             UNKNOWN, f"{what}: this version does not read them", UNREAD_FIX))

    def _first_type(self, source: Source) -> str:
        return next((d.name for d in self.types if d.source is source), "")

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
                        around = [m for d in decls if d.source is decl.source and d.start <= decl.start and method.start <= d.body[1]
                                  for m in marks_before(d.source, d.start)]
                        skipped = any(m.name in ("Disabled", "Ignore") for m in method.marks + around)
                        self.reading.tests.append(RefusalTest(value, method.source.at(method.start),
                                                              bool(re.search(pattern, body)), skipped))
