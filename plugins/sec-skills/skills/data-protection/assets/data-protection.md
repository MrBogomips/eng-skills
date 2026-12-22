---
census: docs/security/personal-data.md   # SEC-D1: the census, committed
census_test: null                    # SEC-D1: the command that runs the census test alone, without a shell
census_test_file: null               # SEC-D1: the file of that test
classes:                             # SEC-D1, SEC-D5, SEC-D6: the project's scale, from the least to the most sensitive
  - {class: contact, encrypt: false, trace_access: false}
  - {class: private, encrypt: false, trace_access: true}
  - {class: restricted, encrypt: true, trace_access: true}
retention: []                        # SEC-D2: named times; drop the [], one per line:
#  - {name: guest-12m, keep: 12 months after the last stay, stated_in: docs/privacy.md, enforced_by: src/Jobs/GuestCleanup.cs, tested_by: tests/GuestCleanupTests.cs}   # a list of paths when there are more; stated_in is for the reviewer, no check reads it
decisions_dir: docs/adr              # where the project's decisions are
exceptions: []                       # accepted decisions that waive a rule for one subject; drop the [], one per line:
#  - {rule: SEC-D2, subject: guest-12m, decision: "0012"}
---

# Data protection tailoring

Written by the `data-protection` skill of sec-skills. The front matter above is read by the checks in
`.sec-skills/scripts/data_protection.py`; nothing below it is.

## What the classes mean

- `contact`: what is needed to reach someone or recognize them in daily work.
- `private`: what a person would not expect others to read: free text, habits, movements, children.
- `restricted`: what does harm on its own when it gets out: document and account numbers, codes that open something, health.

## To confirm

Choices proposed and not confirmed by a person yet, one per line.

## Notes
