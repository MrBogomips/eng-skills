# Environments rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted
decision whose `realizes` lists a rule adopts, specializes or waives it: a review then reports the case under
*Waived by the project*. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not a
waiver.

Severity: **high** breaks production, exposes a secret or lets a trial touch real data; **medium** makes what was
tried differ from what runs, or a choice impossible to judge; **low** adds a part nobody needs.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-4`: repetitive work done by a script; `—`:
none). *Variants* names the tailoring key of `.ops-skills/environments.md` (`—`: none). *Verified by* says how:
`check <id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-E1 | high | Every setting a service reads has, in each environment, a value that is not empty or a declared store that gives it. | Settings of the services. Not to those of `optional`, nor to settings of a framework that the code never names. | `services`, `environments`, `optional` | check `settings`; review, for a stack or a form the check does not read: the same comparison by hand. | EFF-4 |
| OPS-E2 | high | No secret has its value in the repository, in an image or in infrastructure code. It is known by its name, and the project says where it lives and who rotates it. | Every environment but a developer's machine. What a secret is comes from the project's data classification, or from the `sec-skills` plugin when it is installed. | `secrets`; `choices.configuration` | check `settings`; review: values under a name that does not tell, build arguments, files copied into an image, infrastructure state, a secret with no owner. | EFF-4 |
| OPS-E3 | high | An environment shares no data, queue or account with production. | Every environment but the one marked `production`. Not to a read-only copy with no personal data. | `isolated` | check `settings`; review: resources that are not settings, values held in a store, and names missing from `isolated`. | EFF-4 |
| OPS-E4 | medium | Behaviour differs between environments through settings, never through a test on the environment's name. | Application code. Not to a developer's tools switched on in development. | — | check `settings`; review: whether the test changes what users get. | EFF-4 |
| OPS-E5 | medium | A setting that is missing or out of range stops the service at start, with its name. No default in the code stands in for it. | Settings the service cannot work without, and those whose wrong value shows late. Not to those of `optional`. | `optional` | check `settings`, for a setting whose only value is in the code; review: a default left in the code for a setting the files give; a value first read or parsed while serving a request. | — |
| OPS-E6 | medium | What was tried is what runs: one artifact, built once, moves from one environment to the next, under a name that never changes. | Services released to more than one environment. | `choices.environments` | review: a build per environment, a movable tag, a settings file that forces a rebuild. | — |
| OPS-E7 | medium | What an environment is made of can be made again from the repository: resources, queues, network rules, access. A change by hand is written down, with its end. | Shared environments. | `choices.iac` | review: resources named in documents or settings and absent from the infrastructure code; exceptions with no end. | — |
| OPS-E8 | medium | Each of the seven platform choices is made or declared open, with its reason, what was discarded and what would reopen it. | The project as a whole. | `choices` | check `choices`; review: a reason that contradicts a stated fact. | EFF-4 |
| OPS-E9 | medium | The monthly cost of all environments is estimated by item, says where each figure comes from, and stays within the limit. | Projects with a running cost. | `costs` | check `choices`; review: an item that runs and is not in the list, a size far from the load. | EFF-4 |
| OPS-E10 | low | A broker, a gateway or a further deployment unit answers a need the project has today. | Projects that have one, or propose one. | `choices` | review: the reason names no such need. | — |

How the pipeline builds, promotes and guards its own secrets belongs to the `delivery` skill's rules.
