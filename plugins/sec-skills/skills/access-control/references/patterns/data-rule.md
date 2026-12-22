---
pattern: data-rule
rules: [SEC-A3, SEC-A7]
---

# Data rule in one layer

- **One predicate per rule**, with a name ("appointments of the caller's carrier"), used by reads, lists, exports and
  commands alike.
- **In the declared layer only.** Endpoints pass the caller on; they do not compare. With `persistence`, the filter is
  on by default and turning it off is explicit and visible.
- **Input:** the caller's identity from the validated credential. The request never says whose record it is, and its
  body holds only the fields that caller may set.
- **Outcome:** a record outside the rule answers like one that does not exist, unless the project decided otherwise.
- **Test:** two owners, one record each; every operation of the resource is tried on the other's record.
