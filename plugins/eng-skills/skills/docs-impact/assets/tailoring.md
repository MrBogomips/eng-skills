---
# Every value below is an example: replace it, or take its key away, then this line. Keep the other comments.
# A key that is not here has the default that the skill describes.
docs:                                  # the documents to check, one --docs each
  - README.md
  - docs/**
source: https://github.com/example/payments-docs.git    # where the documents live when not in this repository
source_ref: main
map:                                   # code and the pages that describe it with no word in common, one --map each
  - code: src/refunds/**
    docs: docs/api/refunds.md
pages: on                              # on | off: detection of GitHub Pages and check of its navigation
---

# Tailoring: docs-impact

Which documents a change of this project can make wrong. Read and written by the `docs-impact` skill. No script reads
it: the skill passes the values.

## Notes

What the keys cannot say.
