#!/usr/bin/env bash
# Prepares a small payments library in the current, empty folder, with the documentation settings in the form used up
# to 0.14, and a branch that changes how refunds are rounded.
set -euo pipefail
commit() { git add -A && git -c commit.gpgsign=false -c user.name=dev -c user.email=dev@example.com commit -qm "$1"; }
git init -q -b main
mkdir -p pay handbook
cat > AGENTS.md <<'Y'
# Pay

Run the tests with `python3 -m unittest`.

## Documentation
- Reference ID patterns: `PAY-FR-\d+`
- Published as a whole: `handbook/**`
- Document language: English (code identifiers: English)
- Spelling: British
- Docs impact map: `pay/refunds.py` => `handbook/money-back.md`
- Docs pages: off
Y
cat > handbook/money-back.md <<'Y'
# Money back

A customer gets back part of a payment, or all of it. A part is rounded down to the cent.
Y
cat > pay/refunds.py <<'Y'
from decimal import ROUND_DOWN, Decimal


def refund(paid: Decimal, share: Decimal) -> Decimal:
    # PAY-FR-31: a share between 0 and 1 of what was paid
    if not 0 < share <= 1:
        raise ValueError("share")
    return (paid * share).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
Y
commit 'feat: refunds'
git switch -qc feature/rounding
sed -i.bak 's/ROUND_DOWN/ROUND_HALF_UP/g' pay/refunds.py && rm pay/refunds.py.bak
commit 'fix: round a refund to the nearest cent'
