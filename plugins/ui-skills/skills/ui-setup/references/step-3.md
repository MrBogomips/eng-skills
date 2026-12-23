# Step 3: visual references and the slow level

After it, a pull request fails when a kit component or a key page looks different, or when a critical flow breaks.
All of it runs in CI only: images rendered on another machine differ.

1. Install the packages of step 3, [../assets/playwright/playwright.config.ts](../assets/playwright/playwright.config.ts)
   in the root and [../assets/playwright/visual/stories.spec.ts](../assets/playwright/visual/stories.spec.ts) in
   `tests/visual/`. Vitest collects every `*.spec.ts` by default: when the project has tests of its own, exclude
   `tests/visual/` and `tests/e2e/` from theirs, and see them pass. Run `build` and `build-storybook` once: the slow
   level calls both, and only in CI.
2. **Flows.** One end-to-end test for each critical flow, in `tests/e2e/`, with the page scan of
   [../assets/playwright/e2e/page.spec.ts](../assets/playwright/e2e/page.spec.ts). Ask which flows are critical, or propose them
   as an open choice. A flow needs a running backend or simulated responses: say which it uses.
3. **Key pages.** List the few screens worth an image in the reply. The tag `key-page` on their main story is a change
   to a screen, so it goes in a later change of its own (UI-D2).
4. **CI.** Add the jobs `slow` and `visual-references` of [../assets/ci/ui-checks.yml](../assets/ci/ui-checks.yml),
   with the container image of the installed Playwright version. The logic is in
   `.ui-skills/scripts/visual-references.sh`, which any CI can call; the job only opens the pull request. Opening it
   needs the repository setting that lets Actions create pull requests: without it the job prints the link instead.
   Do not change that setting yourself.
5. **Raise the step** to 3.

The first run has no references: it ends "not run" and proposes them in a pull request of their own. A person looks at
the images and merges it; then the slow level can pass. Tell the user this before they see a red check.

**See each one fail:** the slow level cannot run here. Run `level slow` and see it say "not run"; say in the reply
that the first run in CI is still to be seen.
