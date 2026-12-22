---
fields:
  - {field: Guest.Email, class: contact, purpose: booking confirmation, retention: guest-12m}
not_personal:
  - Room.Number
destinations:
  - {destination: mail service, fields: [Guest.Email], purpose: booking confirmation}
---

# Personal data census

Every stored field is listed above: a test compares the list with the data model. Add a field here in the same change
that adds it to the code. Classes and retention times are defined in `.sec-skills/data-protection.md`.

## Notes
