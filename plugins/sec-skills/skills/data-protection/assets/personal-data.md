---
fields: []                           # drop the [], one per line:
#  - {field: Guest.Email, class: contact, purpose: booking confirmation, retention: guest-12m}
not_personal: []                     # every other stored field, by name, one per line:
#  - Room.Number
other_stores: []                     # personal data the data model does not declare:
#  - {store: scan folder, field: Scan.Passport, class: restricted, purpose: police register, retention: guest-12m}
destinations: []                     # who receives personal data:
#  - {destination: mail service, fields: [Guest.Email], purpose: booking confirmation}
---

# Personal data census

Every stored field is listed above: a test compares the list with the data model. Add a field here in the same change
that adds it to the code. Classes and retention times are defined in `.sec-skills/data-protection.md`.

## Notes
