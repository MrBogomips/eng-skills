"""Reads the operations of an ASP.NET Core project: minimal API endpoints, controllers, hubs, policies and tests."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from access_model import (PERMISSION, PUBLIC, ROLES, SIGNED_IN, UNKNOWN, Declaration, Operation, Reading, RefusalTest,
                          UNREAD_FIX, roles_value, settle)
from sec_source import (IDENTIFIER, Constants, Mark, Source, TypeDecl, attributes_in, close_of, marks_before, methods,
                        open_of, split_top, trim, types)

HTTP = {"HttpGet": "GET", "HttpPost": "POST", "HttpPut": "PUT", "HttpDelete": "DELETE", "HttpPatch": "PATCH",
        "HttpHead": "HEAD", "HttpOptions": "OPTIONS"}
MAP_VERBS = {"MapGet": "GET", "MapPost": "POST", "MapPut": "PUT", "MapDelete": "DELETE", "MapPatch": "PATCH"}
CONTROLLER_MAPS = {"MapControllers", "MapControllerRoute", "MapDefaultControllerRoute", "MapAreaControllerRoute"}
NOT_ENDPOINTS = {"MapGroup", "MapWhen", "MapFrom", "MapPath"}
KNOWN_MAPS = {"MapMethods", "MapHub", "MapGrpcService", "MapRazorPages", "MapRazorComponents", "MapBlazorHub",
              "MapHealthChecks", "MapOpenApi", "MapSwagger", "MapIdentityApi", "MapReverseProxy", "MapGraphQL",
              "MapMcp", "MapFallback", "MapFallbackToFile", "MapFallbackToPage", "MapFallbackToController"}
BUILDER_TYPES = r"(?:WebApplication|IEndpointRouteBuilder|RouteGroupBuilder|IVersionedEndpointRouteBuilder)"
REFUSED = r"\bForbidden\b|\b403\b|AccessDenied|\bForbid\w*Result\b"
REFUSED_SIGNED_OUT = r"\bUnauthorized\b|\b401\b"


@dataclass
class Call:
    name: str
    start: int
    args: tuple[int, int]


@dataclass
class Context:
    """Where an endpoint is mapped: its route prefix and the declarations its group applies."""
    prefix: str = ""
    declarations: list = field(default_factory=list)
    returned: list = field(default_factory=list)    # asked by a caller on the group its extension method returns


def _calls_after(code: str, index: int) -> list[Call]:
    """The calls chained after the closing bracket at index."""
    out, pattern = [], re.compile(rf"\s*!?\s*\??\.\s*({IDENTIFIER})\s*(?:<[^()]*?>)?\s*(\()?")
    while True:
        match = pattern.match(code, index + 1)
        if not match or not match.group(2):
            return out
        index = close_of(code, match.end() - 1)
        out.append(Call(match.group(1), match.start(1), (match.end(), index)))


def _receiver(code: str, dot: int) -> tuple[str, list[Call], int]:
    """(base identifier, calls between it and the dot, start) of the expression that ends at the dot."""
    calls, i = [], dot
    while True:
        while i > 0 and (code[i - 1].isspace() or code[i - 1] in "!?"):
            i -= 1
        if i > 0 and code[i - 1] == ")":
            close, begin = i - 1, open_of(code, i - 1)
            word = re.search(rf"({IDENTIFIER})\s*(?:<[^()]*?>)?\s*$", code[max(0, begin - 200):begin]) if begin > 0 else None
            if not word:
                return "", calls, max(begin, 0)
            i = begin - (len(code[max(0, begin - 200):begin]) - word.start(1))
            calls.insert(0, Call(word.group(1), i, (begin + 1, close)))
        else:
            word = re.search(rf"({IDENTIFIER})$", code[max(0, i - 200):i])
            if not word:
                return "", calls, i
            i -= len(word.group(1))
            before = code[:i].rstrip()
            if not before.endswith("."):
                return word.group(1), calls, i
            i = len(before) - 1
            continue
        before = code[:i].rstrip()
        if not before.endswith("."):
            return "", calls, i
        i = len(before) - 1


class DotnetReader:
    def __init__(self, sources: list[Source], tests: list[Source], markers: list[str], tag: str, assertions: list[str]):
        self.sources, self.tests, self.markers, self.tag = sources, tests, set(markers), tag
        self.refused = "|".join([REFUSED] + [re.escape(a) for a in assertions])
        self.types = [d for s in sources for d in types(s)]
        self.by_name: dict[str, list[TypeDecl]] = {}
        for decl in self.types:
            self.by_name.setdefault(decl.name, []).append(decl)
        self.constants = Constants(sources, self.types)
        self.reading = Reading("ASP.NET Core", files=len(sources), test_files=len(tests))

    def read(self) -> Reading:
        self._policies()
        controllers = Context()
        for source in self.sources:
            for match in re.finditer(rf"\.\s*(Map(?:[A-Z]\w*)?)\s*(<[^()]*?>)?\s*\(", source.code):
                self._map_call(source, match, controllers)
        self._controllers(controllers)
        self._notes()
        self._tests()
        return self.reading

    # ---------------------------------------------------------------- declarations

    def _declare(self, mark_name: str, spans: list, source: Source, where: str, inherited: bool) -> list[Declaration]:
        """The declarations of one attribute or of one convention call; empty when it says nothing about access."""
        if mark_name == "AllowAnonymous":
            return [Declaration(PUBLIC, "", where, inherited)]
        if mark_name in self.markers:
            return [self._named(source, a, b, where, inherited, marker=True) for _, a, b in spans] or \
                   [Declaration(UNKNOWN, f"{mark_name} without a permission", where, inherited)]
        if mark_name not in ("Authorize", "RequireAuthorization"):
            return []
        out = []
        for name, a, b in spans:
            if name in (None, "Policy", "policy", "policyNames"):
                out.append(self._named(source, a, b, where, inherited))
            elif name == "Roles":
                value = self.constants.evaluate(source, a, b, self._owner(source, a))
                out.append(Declaration(ROLES, roles_value([r.strip() for r in value.split(",")]), where, inherited)
                           if value else Declaration(UNKNOWN, source.text[a:b], where, inherited))
        return out or [Declaration(SIGNED_IN, "", where, inherited)]

    def _named(self, source: Source, a: int, b: int, where: str, inherited: bool, marker: bool = False) -> Declaration:
        value = self.constants.evaluate(source, a, b, self._owner(source, a))
        if value is None and marker and re.fullmatch(rf"(?:{IDENTIFIER}\s*\.\s*)+{IDENTIFIER}", source.code[a:b]):
            value = ".".join(re.findall(IDENTIFIER, source.code[a:b])[-2:])     # a member of an enumeration
        return Declaration(PERMISSION, value, where, inherited) if value else \
            Declaration(UNKNOWN, source.text[a:b], where, inherited)

    def _owner(self, source: Source, index: int) -> str:
        inside = [d for d in self.types if d.source is source and d.body[0] <= index < d.body[1]]
        return max(inside, key=lambda d: d.body[0]).name if inside else ""

    def _from_marks(self, marks: list[Mark], inherited: bool) -> list[Declaration]:
        return [d for m in marks for d in self._declare(m.name, m.spans(), m.source, m.source.at(m.start), inherited)]

    def _from_calls(self, source: Source, calls: list[Call], inherited: bool) -> list[Declaration]:
        out = []
        for call in calls:
            spans = [(None, a, b) for a, b in split_top(source.code, *call.args)]
            out += self._declare(call.name, spans, source, source.at(call.start), inherited)
        return out

    # ---------------------------------------------------------------- endpoints

    def _map_call(self, source: Source, match: re.Match, controllers: Context) -> None:
        name, code = match.group(1), source.code
        if name in NOT_ENDPOINTS or (name == "Map" and match.group(2)):
            return
        args = (match.end(), close_of(code, match.end() - 1))
        spans = split_top(code, *args)
        base, before, begin = _receiver(code, match.start())
        if any(name in MAP_VERBS and n == name for n, _, _, _ in self._enclosing_extensions(source, begin)):
            return              # the project's own version of a verb: its callers are the operations
        known = name in MAP_VERBS or name in KNOWN_MAPS or name in CONTROLLER_MAPS
        if name == "Map" and not (len(spans) >= 2 and code[spans[0][0]:].startswith(('"', '@"', '$"'))
                                  and self._is_builder(source, base, begin, before)):
            return
        if not known and name != "Map":
            if self._extensions(name) or not self._is_builder(source, base, begin, before):
                return
        after = self._conventions(source, begin, _calls_after(code, args[1]))
        own = self._from_calls(source, after, inherited=False)
        for context in self._contexts(source, base, before, begin, frozenset()):
            if name in CONTROLLER_MAPS:
                controllers.declarations += context.declarations + self._from_calls(source, after, inherited=True)
                continue
            handler = self._handler_marks(source, spans)
            identifier = self._identifier(source, name, spans, context.prefix)
            self.reading.operations.append(settle(identifier, source.at(match.start(1)),
                                                  context.declarations + own + handler))

    def _identifier(self, source: Source, name: str, spans: list, prefix: str) -> str:
        route = self.constants.evaluate(source, *spans[0], self._owner(source, spans[0][0])) if spans else None
        if route is None and name in MAP_VERBS and self._extensions(name):
            route = next((v for a, b in spans[1:] for v in [self.constants.evaluate(source, a, b)] if v is not None), None)
        verb = MAP_VERBS.get(name)
        if name == "MapMethods" and len(spans) > 1:
            verbs = re.findall(r'"([A-Za-z]+)"', source.text[spans[1][0]:spans[1][1]])
            verb = ",".join(sorted(v.upper() for v in verbs)) or "ANY"
        if verb or name == "Map":
            path = join_route(prefix, route) if route is not None else f"{prefix}/({_shorten(source, spans)})"
            return f"{verb or 'ANY'} {path}"
        return f"{name} {join_route(prefix, route)}" if route else f"{name} {prefix or '/'}"

    def _handler_marks(self, source: Source, spans: list) -> list[Declaration]:
        """Attributes written on the handler: before a lambda, or on the method a method group names."""
        if not spans:
            return []
        a, b = spans[0] if self._extensions_of_verb(source, spans) else spans[-1]
        marks, i = [], a
        while source.code[i:i + 1] == "[":
            close = close_of(source.code, i)
            marks += attributes_in(source, i, close)
            i = trim(source.code, close + 1, b)[0]
        chain = re.fullmatch(rf"(?:({IDENTIFIER})\s*\.\s*)?({IDENTIFIER})", source.code[a:b])
        if chain:
            owners = self.by_name.get(chain.group(1) or self._owner(source, a), [])
            marks += [m for d in owners for method in methods(d) if method.name == chain.group(2) for m in method.marks]
        return self._from_marks(marks, inherited=False)

    def _extensions_of_verb(self, source: Source, spans: list) -> bool:
        """Whether the handler comes first, as in the versions of MapGet and the like some projects write."""
        first = source.code[spans[0][0]:spans[0][1]]
        return len(spans) == 1 or bool(re.fullmatch(rf"(?:{IDENTIFIER}\s*\.\s*)?{IDENTIFIER}", first)
                                       and source.code[spans[1][0]] in '"@$')

    def _conventions(self, source: Source, begin: int, chained: list[Call]) -> list[Call]:
        """The chained calls, plus those made later on the variable the expression is assigned to."""
        assigned = re.search(rf"({IDENTIFIER})\s*=\s*(?:await\s+)?$", source.code[max(0, begin - 200):begin])
        return chained + (self._later_calls(source, assigned.group(1), begin) if assigned else [])

    @staticmethod
    def _later_calls(source: Source, variable: str, begin: int) -> list[Call]:
        out = []
        for match in re.compile(rf"(?<=[;{{}}])\s*{variable}\s*(?=\.)").finditer(source.code, begin):
            for call in _calls_after(source.code, match.end() - 1):
                if call.name.startswith("Map"):
                    break           # what follows applies to the endpoint mapped there, not to the variable
                out.append(call)
        return out

    def _extensions(self, name: str) -> list[tuple[Source, str, tuple[int, int]]]:
        """Methods of the project that map endpoints on a builder: (source, parameter name, body)."""
        out = []
        for source in self.sources:
            for match in re.finditer(rf"\b{name}\s*(?:<[^()]*?>)?\s*\(\s*this\s+[\w.]*{BUILDER_TYPES}\s+({IDENTIFIER})", source.code):
                close = close_of(source.code, source.code.index("(", match.start()))
                brace = re.compile(r"\s*(\{|=>)").match(source.code, close + 1)
                if brace and brace.group(1) == "{":
                    out.append((source, match.group(1), (brace.end(), close_of(source.code, brace.end() - 1))))
                elif brace:
                    out.append((source, match.group(1), (brace.end(), source.code.find(";", brace.end()))))
        return out

    def _is_builder(self, source: Source, base: str, begin: int, before: list[Call]) -> bool:
        if any(c.name == "MapGroup" for c in before):
            return True
        if not base:
            return False
        return bool(re.search(rf"{BUILDER_TYPES}\s+{base}\b|\b{base}\s*=[^;]*(?:\.\s*Build\s*\(\s*\)|\bMapGroup\s*\(|\bWebApplication\s*\.)",
                              source.code[:begin]))

    def _contexts(self, source: Source, base: str, before: list[Call], begin: int, seen: frozenset) -> list[Context]:
        """Every context an expression can stand for: one per place that calls the method it is a parameter of."""
        contexts = self._base_contexts(source, base, begin, seen) if base else [Context()]
        for call in before:
            if call.name == "MapGroup":
                spans = split_top(source.code, *call.args)
                route = self.constants.evaluate(source, *spans[0], self._owner(source, call.start)) if spans else ""
                contexts = [Context(join_route(c.prefix, route if route is not None else "(group not resolved)"),
                                    list(c.declarations), list(c.returned)) for c in contexts]
            else:
                more = self._from_calls(source, [call], inherited=True)
                contexts = [Context(c.prefix, c.declarations + more, list(c.returned)) for c in contexts]
        return contexts

    def _base_contexts(self, source: Source, base: str, begin: int, seen: frozenset) -> list[Context]:
        key = (source.rel, base, begin)
        if key in seen or len(seen) > 20:
            return [Context()]
        seen = seen | {key}
        assignments = list(re.finditer(rf"\b{base}\s*=(?![=>])\s*(?:await\s+)?", source.code[:begin]))
        parameter = [(s, p, body, name) for name, s, p, body in self._enclosing_extensions(source, begin)]
        written = max((m.end() for m in re.finditer(rf"{BUILDER_TYPES}\s+{base}\s*[,)]", source.code[:begin])), default=-1)
        if assignments and assignments[-1].start() > written:
            start = assignments[-1].end()
            stop = source.code.find(";", start)
            dots = _chain_end(source.code, start, len(source.code) if stop < 0 else stop)
            if dots:
                inner_base, calls, inner_begin = dots
                later = self._later_calls(source, base, start)
                contexts = self._contexts(source, inner_base, calls + later, inner_begin, seen)
                if parameter and re.search(rf"\breturn\s+{base}\s*[;.]", source.code[slice(*parameter[-1][2])]):
                    return [Context(c.prefix, c.declarations + c.returned) for c in contexts]
                return contexts
            return [Context()]
        own = self._from_calls(source, self._later_calls(source, base, written), inherited=True) if written >= 0 else []
        if parameter and parameter[-1][1] == base:
            name = parameter[-1][3]
            found = []
            for other in self.sources:
                for match in re.finditer(rf"\.\s*{name}\s*(?:<[^()]*?>)?\s*\(", other.code):
                    b, calls, start = _receiver(other.code, match.start())
                    asked = self._from_calls(other, _calls_after(other.code, close_of(other.code, match.end() - 1)), True)
                    found += [Context(c.prefix, c.declarations + own, asked) for c in self._contexts(other, b, calls, start, seen)]
            return found or [Context("", own)]
        return [Context("", own)]

    def _enclosing_extensions(self, source: Source, index: int) -> list[tuple]:
        out = []
        for match in re.finditer(rf"\b(Map\w*|\w*Endpoints?\w*|\w*Routes?\w*|\w+)\s*(?:<[^()]*?>)?\s*\(\s*this\s+[\w.]*{BUILDER_TYPES}\s+({IDENTIFIER})", source.code[:index]):
            close = close_of(source.code, source.code.index("(", match.start()))
            brace = re.compile(r"\s*(\{|=>)").match(source.code, close + 1)
            if not brace:
                continue
            end = close_of(source.code, brace.end() - 1) if brace.group(1) == "{" else source.code.find(";", brace.end())
            if brace.end() <= index <= (end if end >= 0 else len(source.code)):
                out.append((match.group(1), source, match.group(2), (brace.end(), end)))
        return out

    # ---------------------------------------------------------------- controllers

    def _is_controller(self, decl: TypeDecl, seen: frozenset = frozenset()) -> bool:
        if decl.kind not in ("class", "record") or decl.name in seen:
            return False
        if re.search(r"\babstract\b", decl.source.code[max(0, decl.start - 60):decl.start].rpartition(";")[2].rpartition("}")[2]):
            return False
        names = {m.name for m in marks_before(decl.source, decl.start)}
        if "NonController" in names:
            return False
        return decl.name.endswith("Controller") or "ApiController" in names or self._has_controller_base(decl, seen)

    def _has_controller_base(self, decl: TypeDecl, seen: frozenset) -> bool:
        if set(decl.bases) & {"Controller", "ControllerBase"}:
            return True
        return any(self._has_controller_base(d, seen | {decl.name}) for b in decl.bases if b not in seen
                   for d in self.by_name.get(b, []))

    def _lineage(self, decl: TypeDecl, seen: frozenset = frozenset()) -> list[TypeDecl]:
        """The class, its other parts and its base classes in the project, nearest first."""
        if decl.name in seen:
            return []
        parts = [d for d in self.by_name[decl.name] if d.kind == decl.kind]
        bases = [b for part in parts for b in part.bases]
        return parts + [x for b in dict.fromkeys(bases) for d in self.by_name.get(b, [])[:1]
                        for x in self._lineage(d, seen | {decl.name})]

    def _controllers(self, context: Context) -> None:
        done = set()
        for decl in self.types:
            if decl.name in done or not self._is_controller(decl):
                continue
            done.add(decl.name)
            lineage = self._lineage(decl)
            marks = [m for d in lineage for m in marks_before(d.source, d.start)]
            shared = context.declarations + self._from_marks(marks, inherited=True)
            route = next((self._route(m) for m in marks if m.name == "Route"), None)
            seen_actions = set()
            for part in lineage:
                for method in methods(part):
                    signature = (method.name, method.source.rel, method.start)
                    overridden = any(name == method.name and rel != part.name for name, rel in seen_actions)
                    if method.public and signature not in done and not overridden:
                        self._action(decl, method, route, shared)
                        done.add(signature)
                for method in methods(part):
                    seen_actions.add((method.name, part.name))

    def _route(self, mark: Mark) -> str | None:
        spans = [s for s in mark.spans() if s[0] in (None, "template")]
        return self.constants.evaluate(mark.source, spans[0][1], spans[0][2], self._owner(mark.source, mark.start)) if spans else None

    def _action(self, decl: TypeDecl, method, route: str | None, shared: list[Declaration]) -> None:
        names = {m.name for m in method.marks}
        flat = method.source.code[max(0, method.start - 200):method.start]
        if "NonAction" in names or re.search(r"\bstatic\b[^;{}]*$", flat):
            return
        verbs = [(HTTP[m.name], self._route(m)) for m in method.marks if m.name in HTTP]
        own_route = next((self._route(m) for m in method.marks if m.name == "Route"), None)
        declared = shared + self._from_marks(method.marks, inherited=False)
        controller = decl.name[:-10] if decl.name.endswith("Controller") else decl.name
        for verb, template in verbs or [("ANY", None)]:
            template = template if template is not None else own_route
            path = template if (template or "").startswith(("/", "~/")) else join_route(route or "", template or "")
            if route is None and template is None:
                path = f"/{controller}/{method.name}"
            path = path.lstrip("~").replace("[controller]", controller).replace("[action]", method.name)
            self.reading.operations.append(settle(f"{verb} {path if path.startswith('/') else '/' + path}",
                                                  method.source.at(method.start), declared))

    # ---------------------------------------------------------------- roles, tests, notes

    def _policies(self) -> None:
        for source in self.sources:
            for match in re.finditer(r"\.\s*AddPolicy\s*\(", source.code):
                spans = split_top(source.code, match.end(), close_of(source.code, match.end() - 1))
                if len(spans) < 2:
                    continue
                name = self.constants.evaluate(source, *spans[0], self._owner(source, spans[0][0]))
                if name is None or source.code[:match.start()].rstrip().endswith("AddCors"):
                    continue
                self.reading.named_in_code = True
                self.reading.grants[name] = (self._policy_roles(source, spans[1]), source.at(match.start()))

    def _policy_roles(self, source: Source, span: tuple[int, int]) -> list[str] | None:
        calls = re.findall(r"\b(Require\w+|AddRequirements)\b", source.code[span[0]:span[1]])
        if calls and set(calls) == {"RequireAuthenticatedUser"}:
            return ["*"]
        if [c for c in calls if c != "RequireAuthenticatedUser"] != ["RequireRole"]:
            return None
        match = re.compile(r"\bRequireRole\s*\(").search(source.code, span[0], span[1])
        roles = [self.constants.evaluate(source, a, b, self._owner(source, a))
                 for a, b in split_top(source.code, match.end(), close_of(source.code, match.end() - 1))]
        return roles if roles and None not in roles else None

    def _notes(self) -> None:
        code = "\n".join(s.code for s in self.sources)
        if re.search(r"\bFallbackPolicy\s*=|\bSetFallbackPolicy\s*\(", code):
            self.reading.notes.append("a fallback policy covers operations without a declaration at run time; they are "
                                      "reported all the same, because the permission they need is not named")
        elif self.reading.operations:
            self.reading.notes.append("no fallback policy in the code: nothing there refuses a call to an operation with nothing declared")
        if re.search(r"\bIAuthorizationPolicyProvider\b|\bDefaultAuthorizationPolicyProvider\b", code):
            self.reading.named_in_code = False
            self.reading.notes.append("the project builds policies at run time: names are not compared with the registered ones")
        found = [s.at(m.start()) for s in self.sources for m in re.finditer(r"\busing\s+FastEndpoints\s*;", s.code)]
        if found:
            self.reading.operations.append(Operation("FastEndpoints endpoints (not read)", found[0], UNKNOWN,
                                                     f"this version does not read them ({len(found)} files use the library)",
                                                     UNREAD_FIX))

    def _tests(self) -> None:
        decls = [d for s in self.tests for d in types(s)]
        constants = Constants(self.sources + self.tests, self.types + decls)
        for decl in decls:
            for method in methods(decl):
                for mark in method.marks:
                    value = tag_value(mark, constants, decl.name, self.tag)
                    if value is not False:
                        body = method.source.code[method.body[0]:method.body[1]]
                        skipped = any(m.name in ("Ignore", "Explicit") or any(n == "Skip" for n, _, _ in m.spans())
                                      for m in method.marks)
                        pattern = f"{self.refused}|{REFUSED_SIGNED_OUT}" if self._signed_in_only(value) else self.refused
                        self.reading.tests.append(RefusalTest(value, method.source.at(method.start),
                                                              bool(re.search(pattern, body)), skipped))

    def _signed_in_only(self, permission: str | None) -> bool:
        return self.reading.grants.get(permission, (None,))[0] == ["*"]


def tag_value(mark: Mark, constants: Constants, owner: str, tag: str):
    """The permission a test mark names: ("refuses", "x") or "refuses:x". False when the mark is not the tag."""
    values = [constants.evaluate(mark.source, a, b, owner) for _, a, b in mark.spans()]
    if len(values) == 2 and values[0] == tag:
        return values[1]
    if len(values) == 1 and values[0] and values[0].startswith(f"{tag}:"):
        return values[0][len(tag) + 1:].strip()
    if len(values) == 1 and values[0] is None and re.match(rf'\s*"{re.escape(tag)}:', mark.raw()):
        return None
    return False


def _chain_end(code: str, start: int, stop: int) -> tuple[str, list[Call], int] | None:
    """(base, calls, start) of the call chain written from start to stop; None when it is not one."""
    match = re.compile(rf"\s*({IDENTIFIER})\s*").match(code, start, stop)
    if not match:
        return None
    return match.group(1), _calls_after(code, match.end(1) - 1), match.start(1)


def _shorten(source: Source, spans: list) -> str:
    """What stands for a route that was not resolved: the expression itself, so that it does not move with the lines."""
    text = re.sub(r"\s+", " ", source.text[spans[0][0]:spans[0][1]]) if spans else ""
    return f"route not resolved: {text[:60]}"


def join_route(prefix: str, route: str) -> str:
    joined = "/".join(p for p in (prefix.strip("/"), (route or "").strip("/")) if p)
    return "/" + joined

