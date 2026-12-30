---
summary: Makes a clickable grey page that settles one open question about a new user flow, records who decides and when the trial ends, and keeps the page apart from the application so that it can be deleted.
---

# ui-prototype

Lets people try two or three versions of a flow on a clickable grey page before anyone builds it, and records who decides
and when the trial ends. The page is thrown away; the answer is kept.

## Why

A prototype in the application's colors gets comments on its look, and tends to stay: somebody imports it, or nobody
remembers what it was for. This skill keeps it grey, in a folder of its own, beside a record of the question, of who
decides and of when the trial ends.

## Use cases

### Settle the order of a flow

- **Context:** a clinic does not know whether patients should pick the doctor or the day first.
- **Action:** ask for something the front desk can click through.
- **Result:** one page with both orders, opened with a double click, and a record of what to watch.

### Keep the answer

- **Context:** the trial is over and somebody chose.
- **Action:** say what was chosen and why.
- **Result:** the outcome in the record; from step 2 of the setup, `ui-feature` copies it into the screen's state
  matrix and, once the matrix is approved, deletes the folder in the change that builds the first screen.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
We can't agree on the order of these steps: make something people can click through before we build it.
We tried the two versions: the day first won, nobody got lost. Write it down.
```

## Configuration

`.ui-skills/ui-prototype.md`, in its front matter: `prototype_dir`, `prototypes` by default, is the folder of the
prototypes. It cannot be empty, nor the source folder or one that holds it. The file is committed with the project.

## Inputs and outputs

- **Settings file**: `.ui-skills/ui-prototype.md`, created by `ui-setup`, or by this skill when it is
  missing, with the folder of the prototypes: `prototypes/` by default. In an older project the skill moves that setting out of `.ui-skills/ui-feature.md`.
- **Page**: `prototypes/<flow>/index.html`, with its style and script inside.
- **Record**: `prototypes/<flow>/README.md`: question, options, what to watch, who decides, end, outcome. What nobody
  said stays `open`.

## Requirements

- A browser to open the page. The skill needs no setup and no installed checks.
- With the scripts that [`ui-setup`](../ui-setup/README.md) installs, the check `ui-lint` also reports a prototype that
  shares files with the application (UI-C5) and a color that is not a grey (UI-C7).

## Limitations

- For flows and paths, not for comparing looks: the application's colors, components and styles are left out on purpose.
  [`ui-mockup`](../ui-mockup/README.md) draws the real look.
- UI-C5 sees imports, and files named in page elements and `.css` files. It does not see copied markup, `require()`,
  `fetch`, other sites or a path in the build configuration.
- UI-C7 reads pages and `.css` files. It does not see colors set by a script or given by the browser, nor `lab`, `oklab`
  and `color()`; a tint that is almost grey passes.
- `ui-feature` deletes a prototype in the change that builds the first real screen, once the state matrix that holds the outcome is
  approved. When nothing will be built, the skill proposes to delete it.

## Related skills

- **After this one**: [`ui-mockup`](../ui-mockup/README.md): when the steps are decided and the look of the screens is to be approved.
- **After this one**: [`ui-feature`](../ui-feature/README.md): builds the real screen from the outcome, then deletes the prototype.
- **Pairs with**: [`ui-setup`](../ui-setup/README.md): installs the check that keeps a prototype grey and apart.
