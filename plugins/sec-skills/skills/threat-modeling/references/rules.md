# Threat modeling rule catalog

Rules of the `threat-modeling` skill, prefix `SEC-T`. Each rule has a stable identifier and a fixed severity: a review
or a check cites them and never changes the severity. The tailoring chooses a rule's variant; it never waives a rule.
An exception is an entry of the tailoring's `exceptions`: it names one subject and an accepted decision whose `realizes`
lists the rule. SEC-T2 takes none: a threat is accepted in the model.

Contents: SEC-T1 model current · SEC-T2 threats handled · SEC-T3 what an agent reads · SEC-T4 findings left out.

Severity: **high** leaves a way to do harm that nothing in the code stops; **medium** lets one appear, or hides one,
without anybody noticing. The severity written on a threat is the project's own estimate of the harm: it orders the
work and does not change the severity of a rule.

## SEC-T1 · medium

Every way outside data gets in is in the model, and the model is read again when the code there changes.

- **Applies to:** requests, webhooks, queues, files, feeds and replies the service fetches, replies of a language model,
  text an agent opens on its own, the results of its tools and the descriptions of tools others wrote, text stored
  earlier and read back, what another agent says, and input to agents that work on the repository, such as one that
  reads issues in CI.
- **Does not apply to:** settings and code that only the project's own people can change; the build's packages, a
  subject of `supply-chain`.
- **What counts as outside:** what someone who is not trusted with the result can write or influence. A valid signature
  says who posted a message, not who wrote what is in it: the model says both, in `verified` and `unverified`.
- **What is a finding:** a way in that the model does not have; a boundary described otherwise than the code; a file
  that changed after the model was read against it, or was recorded as read while the model stayed wrong. A
  project without a model has one finding, which names the ways in.
- **Variants:** `model`, where the file is; `source` and `marks`, how a way in is recognized; `watch`, files to add.
- **Verified by:** check `model-current`; the reviewer reads the code for ways in that carry no mark.

## SEC-T2 · high

Every threat is stopped by an invariant the code enforces and a test proves, or accepted by a person in a decision.

- **Applies to:** every threat of the model, and every "always" or "never" it states.
- **Does not apply to:** a threat that belongs to another system: the text of the model names it under "Not looked at",
  with that system and what it promises, and `threats` leaves it out.
- **What counts:** the code refuses, on every path that reaches the same data or action, and a test fails when the
  refusal is taken away. A sentence in a document, a check on the client, or a limit the other side is asked to respect
  is not enforcement. A control outside the repository, such as a gateway, counts when a decision or its own
  configuration shows it: otherwise it is a question under "Decisions needed".
- **What is a finding:** an open threat, which the check names without failing; an invariant the code breaks, or that a
  second path goes around; an acceptance with no accepted decision that names the threat and who took the risk.
- **Variants:** `decisions_dir`.
- **Verified by:** check `threats-handled` for the entries, the files and the decisions; the reviewer reads whether the
  code and the test do what the invariant says.

## SEC-T3 · high

What an agent read from outside never decides an action alone: something outside the language model limits it.

- **Applies to:** every action started by the output of a language model whose input holds text from outside: a tool
  call, a message sent, an address opened, a value stored, a command run, and output shown where it can load an address
  on its own, such as an image or a link preview.
- **Does not apply to:** output a person reads and decides on, when it shows them what the action will do.
- **What counts:** where the action runs, code checks each argument that matters against data the text cannot change: an
  amount against a limit, a receiver against the people involved, an address against a list. What the text could make
  the agent reveal is limited too: the context holds only what the task needs, or no action can carry it outside.
  When arguments cannot be checked, as with commands, the credentials and the network the action runs with make the harm
  impossible. An action that cannot be undone, above the limit, waits for a person.
- **What does not count:** instructions in the prompt, however firm; a filter that looks for suspicious words; another
  language model that judges the text; a signature on the message that carried it.
- **Variants:** none.
- **Verified by:** the reviewer, who follows each action from its arguments to its effect.

## SEC-T4 · medium

A class of findings reviewers leave out has a reason, and hides no threat and no rule.

- **Applies to:** the entries of `finding_classes` with `report: false`.
- **Does not apply to:** classes with `report: true`.
- **What is a finding:** no reason; a reason the code or a decision contradicts; a class so wide that it covers a threat
  of the model or a rule of a catalog. Such a class leaves out nothing: the review reports what it would have hidden.
- **Variants:** `finding_classes` in the model.
- **Verified by:** check `threats-handled` for the reason; the reviewer for the rest.
