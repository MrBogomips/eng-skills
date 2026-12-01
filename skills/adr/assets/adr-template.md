---
id: "{NNNN}"
title: "{Title}"
status: "{proposed}"
date: "{YYYY-MM-DD}"
deciders: "{who decides}"
rule: "{What the decision imposes, one prescriptive sentence, at most 25 words.}"
scope: [{values from the scope vocabulary in the tailoring}]
tags: [{free themes}]
last_reviewed: "{YYYY-MM-DD}"
# Lineage, only on the newer ADR, omit the keys that do not apply:
supersedes: ["{NNNN}"]
refines: ["{NNNN}"]
related_to: ["{NNNN}"]
# Optional: IDs of rules from a method catalogue (for instance a design skill's rule catalogue) or of
# requirements that this ADR adopts, specialises or waives; omit when none.
realizes: ["{RULE-ID}"]
---

# {NNNN}. {Title}

## {heading 1: Status}

**{Proposed}** — {YYYY-MM-DD} — {deciders}

## {heading 2: Context}

{The problem, the constraints and the forces, as facts with their source. No solution here.}

## {heading 3: Decision drivers}

- {Criterion the choice is judged against, measurable where possible.}

## {heading 4: Options considered}

- **{Option, the chosen one included}**: {pros and cons against the drivers; why kept or rejected}.

## {heading 5: Decision}

1. {Verifiable rule.}

## {heading 6: Consequences}

**{Positive}**

- {Benefit.}

**{Negative, accepted}**

- {Cost the decision accepts.}

**{Risks and mitigations}**

- {Risk}: {mitigation}.

## {heading 7: Verification}

{The architecture test, CI gate or review rule that guards the decision, or: left to review.}

## {heading 8: When to revisit}

{Optional. The condition that reopens the decision, not a date.}

## {heading 9: References}

- {Related ADRs, sources, documents.}
