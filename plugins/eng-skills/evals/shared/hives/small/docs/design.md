# Honey labels: design

Status: draft. Requirements: [requirements.md](requirements.md).

A Python script, `labels.py`, run by the volunteer on harvest days, always on the cooperative's laptop:
`python labels.py --place north --jars 80`.

- `label.txt`: the text of the label, with `{beekeeper}`, `{place}`, `{date}` and `{batch}` (R1, R3).
- `places.csv`: one row per place: name, beekeeper, hives (R1, R4).
- `batches.csv`: one row per batch: number, date, place, beekeeper, hives, jars (R4). The script adds the row before it
  prints, and takes the next number from the last row, so an interrupted print never frees a number (R2). Rows are never
  deleted. The folder is the one the cooperative already backs up every night.
- Output: `labels.pdf`, opened for printing and ignored by git.

Setup: Python 3.13 and `pip install reportlab`. Tests: the next number, an interrupted print, a label with every field.
