---
protocol: oidc                       # oidc | saml | own-credentials
identity_provider: self-hosted       # cloud-managed | self-hosted | own-implementation
permission_model: role-based         # SEC-A5: role-based | attribute-based | relationship-based
data_rules_layer: application        # SEC-A3: endpoint | application | persistence | database
data_rules: []                       # SEC-A7: which records a caller may reach; drop the [], one per line:
#  - {name: own shop only, resource: orders, unlimited_roles: [auditor]}
service_calls: none                  # SEC-A8: none | client-credentials | token-exchange | mutual-tls
inventory: docs/security/access-inventory.md   # SEC-A2: the generated file, committed
decisions_dir: docs/adr              # where the project's decisions are
patterns_dir: docs/security/patterns # the project's code reference for each pattern it adopted
refusal_tag: refuses                 # SEC-A4: a test marked with this tag and a permission proves its refusal
refusal_assertions: []               # the project's own assertions that mean "refused", e.g. [AssertRefused]
permission_markers: []               # the project's own attributes, annotations or methods that name a permission
source_dirs: []                      # folders with production code; empty: everything but the tests
test_dirs: []                        # folders with tests; empty: folders named test, tests or *Tests
roles: []                            # who holds each permission, when the code does not say it; drop the [], one per line:
#  - {role: cashier, permissions: [orders.read, orders.cancel]}
exceptions: []                       # accepted decisions that waive a rule for one subject; drop the [], one per line:
#  - {rule: SEC-A1, subject: "GET /metrics", decision: "0007"}
---

# Access control tailoring

Written by the `access-control` skill of sec-skills. The front matter above is read by the checks in
`.sec-skills/scripts/access_control.py`; nothing below it is.

## Notes
