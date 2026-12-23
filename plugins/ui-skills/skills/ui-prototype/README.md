---
summary: Makes a clickable grey page that settles one open question about a new user flow, records who decides and when the trial ends, and keeps the page apart from the application so that it can be deleted.
---

# ui-prototype

Lets people try two or three versions of a flow before anyone builds it. The page is thrown away; the answer is kept.

## Why

A prototype in the application's colors gets comments on its look, and tends to stay: somebody imports it, or nobody
remembers what it was for. This skill keeps it grey, in a folder of its own that the checks hold apart from the
application, beside a record of the question, of who decides and of when the trial ends.

## Use cases

### Settle the order of a flow

- **Context:** a clinic does not know whether patients should pick the doctor or the day first.
- **Action:** ask for something the front desk can click through.
- **Result:** one page with both orders, opened with a double click, and a record of what to watch.

### Keep the answer

- **Context:** the trial is over and somebody chose.
- **Action:** say what was chosen and why.
- **Result:** the outcome in the record; `ui-feature` later moves it into the screen's state matrix and deletes the folder.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
We can't agree on the order of these steps: make something people can click through before we build it.
We tried the two versions: the day first won, nobody got lost. Write it down.
```

## Inputs and outputs

- **Tailoring file**: `.ui-skills/ui-prototype.md`, with the folder of the prototypes, `prototypes/` by default.
- **Page**: `prototypes/<flow>/index.html`, with its style and script inside.
- **Record**: `prototypes/<flow>/README.md`: question, options, what to watch, who decides, end, outcome. What nobody
  said stays `open`.

## Requirements

- A browser to open the page. The skill needs no setup and no installed checks.
- Checks UI-C5 and UI-C7 need the scripts that [`ui-setup`](../ui-setup/README.md) installs.

## Limitations

- For flows and paths, not for comparing looks: colors, components and type are left out on purpose.
- UI-C5 sees files that are loaded, not copied markup, nor a path in the build configuration. UI-C7 does not read colors
  set by a script or given by the browser.
- Nothing deletes a prototype by itself: `ui-feature` does it with the first real screen, or a person does.
