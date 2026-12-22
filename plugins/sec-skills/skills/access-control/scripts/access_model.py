"""What the readers of a stack hand to the checks: operations, declarations, roles and refusal tests."""

from __future__ import annotations

from dataclasses import dataclass, field

PUBLIC = "public"
UNKNOWN = "unknown"         # the permission is there but its value was not resolved, or the exposure was not read
SIGNED_IN = "signed-in"     # any user with a session: no permission is named
NONE = "none"

PERMISSION, ROLES = "permission", "roles"


@dataclass(frozen=True)
class Declaration:
    """One statement of who may call: `kind` is permission, roles, public, signed-in or unknown."""
    kind: str
    value: str = ""
    where: str = ""
    inherited: bool = False     # written on a class, a group or a path pattern, not on the operation


@dataclass
class Operation:
    id: str
    where: str
    permission: str             # a name, public, signed-in, none or unknown; "a + b" needs both, "a | b" either
    problem: str = ""           # why the declaration does not count, empty when it does
    fix: str = ""
    through: str = ""           # where it is made public, when that is not on the operation itself


@dataclass
class RefusalTest:
    permission: str | None      # None: the tag's value was not resolved
    where: str
    asserts_refusal: bool
    skipped: bool


@dataclass
class Reading:
    """Everything a stack reader found in the project."""
    stack: str
    operations: list = field(default_factory=list)
    grants: dict = field(default_factory=dict)          # permission -> (roles or None when not readable, where)
    named_in_code: bool = False                         # the code registers its permissions: one missing there is an error
    tests: list = field(default_factory=list)
    notes: list = field(default_factory=list)           # what the report says about the reading
    files: int = 0
    test_files: int = 0


def names(permission: str) -> list[str]:
    """The permission names in an expression; empty for public, signed-in, none and unknown."""
    if permission in (PUBLIC, UNKNOWN, SIGNED_IN, NONE):
        return []
    return [p.strip(" ()") for part in permission.split(" + ") for p in part.split(" | ")]


def roles_value(roles: list[str]) -> str:
    return "roles:" + ",".join(sorted(roles))


SIGNED_IN_FIX = "name the permission it needs; if every signed-in user may call it, say so with a named permission"
UNDECLARED_FIX = "declare the permission it needs on the operation, or mark the operation itself as public"


UNREAD_FIX = "review these operations by hand, and record who accepted that in a decision listed in exceptions"


def settle(identifier: str, where: str, declarations: list[Declaration], undeclared: str = "") -> Operation:
    """What a list of declarations that all apply to one operation amounts to."""
    own_public = [d for d in declarations if d.kind == PUBLIC and not d.inherited]
    far_public = [d for d in declarations if d.kind == PUBLIC and d.inherited]
    asked = [d for d in declarations if d.kind in (PERMISSION, ROLES, UNKNOWN)]
    if own_public or far_public:
        ignored = [d for d in asked if not d.inherited]
        if ignored:
            return Operation(identifier, where, PUBLIC,
                             f"public because of {(own_public + far_public)[0].where}: the permission at "
                             f"{ignored[0].where} has no effect", "remove one of the two declarations")
        if own_public:
            return Operation(identifier, where, PUBLIC)
        return Operation(identifier, where, PUBLIC, f"public only through {far_public[0].where}, which covers other "
                         "operations too: the next one added there is public without saying it",
                         "mark this operation itself as public, or declare its permission", far_public[0].where)
    if any(d.kind == UNKNOWN for d in asked):
        bad = next(d for d in asked if d.kind == UNKNOWN)
        return Operation(identifier, where, UNKNOWN, f"permission not resolved: {bad.value or bad.where}",
                         "write the permission as a literal or a constant, or name the marker in permission_markers")
    if asked:
        values = list(dict.fromkeys(d.value for d in asked))
        joined = [f"({v})" if " | " in v and len(values) > 1 else v for v in values]
        return Operation(identifier, where, " + ".join(joined))
    if any(d.kind == SIGNED_IN for d in declarations):
        return Operation(identifier, where, SIGNED_IN, "asks for a signed-in user and names no permission", SIGNED_IN_FIX)
    return Operation(identifier, where, NONE, undeclared or "declares neither a permission nor that it is public",
                     UNDECLARED_FIX)
