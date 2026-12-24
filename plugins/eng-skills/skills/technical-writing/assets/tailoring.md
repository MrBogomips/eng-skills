---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
id_patterns: ['FR-\d+', 'PROJ-\d+']    # references that mean nothing to readers outside, passed to scan_leaks.py --pattern
published:                             # files published as a whole, passed to scan_leaks.py --whole
  - docs/user/**
  - contracts/*.yaml
  - CHANGELOG.md
language: English                      # of the documents
code_language: English                 # of names and comments in the code
register_it: tu in docs and UI; Lei in formal email    # only for documents in Italian
content_types:                         # what the pages of a folder are
  - glob: docs/concepts/**
    type: concept
  - glob: docs/guides/**
    type: how-to
glossary: none                         # its path, or none
style_guide: none                      # its path or address, or none
---

# Tailoring: technical-writing

What this project's documents have in common. Read and written by the `technical-writing` skill, read by the
`documentation-writer` and `documentation-reviewer` agents. No script reads it: the skill passes the values.

## Notes

What the keys cannot say.
