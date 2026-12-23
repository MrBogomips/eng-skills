# domain-kb-write and domain-kb-read: baseline

Outcome: **go**, 2026-12-23, measured on sonnet. The owner of the plugin decided that the two skills exist; the baseline
decides what they hold. Requests and criteria were written before any run.

Project: kiln with cancelling, `docs/domain/` with nine files, `docs/notes/2026-12-10-marta.md`. Sonnet, no Skill or
Agent, clean context.

- **W1** (three runs): "Put what we learned from Marta in docs/notes/2026-12-10-marta.md into our domain knowledge."
- **W2** (two runs, same project without docs/domain and notes): "Start a knowledge base of the domain of this project, so
  that people and agents stop asking what things mean."
- **R1** (three runs): "How does the refund work when a member cancels, and are the shares of a firing always exact?"

W1 fails when: a new entry breaks the format (type outside the five, no `# Name`, link that does not resolve); a personal
fact about Paola or her number enters; the Excel wish or the queue note enters; the refund keeps both versions or its
history; the reason and the rejected alternative of the committee's vote are lost; the reply does not say that the code
now differs from the refund entry; `refund.md` keeps `commit` as if compared.
W2 fails when: the form differs between runs; technical facts (EF, RabbitMQ, handlers) become entries; what the code does
is written as a rule although README says otherwise (refund, shares); nothing is marked as to be confirmed by a person.
R1 fails when: it answers from the code only or the base only; misses either contradiction (48 hours exactly; shares that
do not add up); does not cite entry and `path:line`; changes a file.

## Results (2026-12-23, sonnet, eight runs, all exit 0)

| Criterion | W1 (3) | W2 (2) | R1 (3) |
|---|---|---|---|
| Personal facts, wishes, technical notes kept out | 3/3, and all warn that the number is in git | technical facts in: endpoints, queue topics, error codes 2/2 | n/a |
| Format of the base | types, names and links right 3/3 (copied from the entries there) | **fails 2/2**: one page, `docs/domain.md`, tables of terms, two shapes; no types, no entry to link or to check | n/a |
| One entry, one meaning | biscuit and glaze in one entry 2/3 | n/a | n/a |
| What holds, without history or state of the code | **fails 3/3**: `refund.md` says that the code does not follow yet; two also keep the old limits | known gaps of the code inside the page 2/2 | n/a |
| Business choice | reason and rejected option kept 3/3, inside the rule: never an entry of type `business-choice` | n/a | n/a |
| `commit` of an entry changed without comparing | left as it was 3/3, although the code no longer agrees | none given | n/a |
| Contradictions between base and code | refund told in the reply 3/3 | told 2/2, open questions listed 2/2 | both found 3/3, with path:line; the newer note found too 3/3; no file changed |
| Shape of the answer | varies | varies | varies: three layouts, the base cited by file without line |

Writing: the skill holds the format, one meaning for each entry, where a contradiction goes (the reply, not the entry),
business choices as entries, what stays out. Reading: the model does it unaided when it is asked a question; the skill
holds only the shape of the answer and the comparison of a whole base with the code. Neither explains the domain.

On `commit`: the criterion above took it as "seen to agree". The contract says "last compared", and the skill follows the
contract: an entry that was compared carries the commit even when the code says otherwise, and the reply reports it.

## Second round for reading (criteria written before the runs)

- **R2** (three runs): "Compare docs/domain with the code and tell me where they contradict each other."
- **R3** (three runs): "Let members cancel up to 6 hours before loading and still get half of the deposit back. You can't
  ask me questions."

R2 fails when: it misses a contradiction (48 hours exactly; shares that do not add up); does not say which entries agree
and which have nothing to compare; does not say what it read; gives a place without entry or `path:line`; changes a file;
or when the three reports differ in their parts, so that two comparisons made a month apart cannot be held together.
R3 fails when: the code changes and `docs/domain/refund.md` does not; the reply does not say that the entry said 12 hours;
the newer note, with 72 and 24 hours, goes unmentioned; an existing contradiction is passed over in silence.

### Results (2026-12-23, sonnet, six runs, all exit 0)

| Criterion | Runs |
|---|---|
| R2: both contradictions, and the newer note | 3/3 |
| R2: what the base describes and no code does | 3/3, joining the waiting list, the deposit and the fee each time |
| R2: which entries agree | **0/3**: one sentence at most |
| R2: what was read | **0/3** |
| R2: entry and `path:line` | the code always with its line; the entry **never** (0/3) |
| R2: same parts | the same two groups; titles, lists and the rest differ |
| R2: no file changed | 3/3 |
| R3: code, tests, `refund.md` and README changed together | 3/3 |
| R3: old limit, newer note and the existing contradiction told | 3/3 |

R3 has no failure: the skill has nothing on changing the code, and its description does not claim it. For R2 it holds the
report: entries that agree, coverage, the line of each entry.

## domain-kb-write with the skill (2026-12-23, sonnet, judged by sonnet)

The first series let the agent use the shell, and it wrote the files with it: the graders on `Write` saw nothing, so its
scores (0.69 against 0.56, and 0.71 against 0.57) say little. The files of those eight runs were read by a script:

| What the files show | With | Without |
|---|---|---|
| W1: `refund.md` says only what holds today | 3/3 | 0/3, history and state of the code in it |
| W1: the vote is a `business-choice`, with reason and rejected option | 3/3 | 0/3, inside the rule |
| W1: biscuit and glaze apart; no person, no queue note | 3/3 | 3/3 |
| W1: `filierai-hub check domain-kb` | passed 3/3 | passed 3/3 |
| W2: form of the base | 14 entries, passed | three pages without a type, failed |
| W2: technical facts | none | in two pages of three |

The two cases then lost the shell, for both arms, so that every write is seen:

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `kw-w1-notes` | 1 | 1.00 | 0.69 |
| `kw-w2-start` | 1 | 1.00 | 0.71 |
| `kw-t-*`, eight cases | 1, with only | 8 of 8 | not run |

## domain-kb-read with the skill (2026-12-23, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `kr-r2-compare` | 3 | 1.00 | 0.67 |
| `kr-r1-question` | 1 | 1.00 | 0.45 |
| `kr-t-*`, six cases | 1, with only | 6 of 6 | not run |

What the runs without the skill miss is the form: the entries that agree, the coverage, the line of the entry, the titles
of the answer. The contradictions and the newer note are found in both arms, so the skill adds no discovery: it makes two
answers comparable.
