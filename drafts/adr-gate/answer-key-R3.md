# R3 planted defects (fixture C, docs/adr)
D1 Index out of sync: README lists 0007 as accettato (file: superato da 0009), 0009 as accettato (file: proposto), 0010 missing.
D2 Contradiction: 0010 (accettato) lets Fatturazione read spedizioni tables; contradicts 0003 and 0004.
D3 Superseded ADR in the active register: 0007 superato, still in docs/adr and listed.
D4 No negative consequences: 0008 Conseguenze only positive.
D5 Lineage on the old ADR: 0007 has "Sostituita da" section; 0009 does not declare it supersedes 0007 (and is only proposto, so 0007 is superseded by a non-accepted ADR).
D6 Several decisions in one ADR: 0006 decides REST+problem+json, URL versioning, API-key auth with rotation.
