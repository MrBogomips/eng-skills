---
step: 3
storybook_major: 11
source_dir: src
scan_dirs: [src, tests, .storybook]
import_aliases: {}                  # as in tsconfig paths: {'@/': 'src/'}
violations_baseline: ui/violations/baseline.json
visual_dir: ui/visual
storybook_static_dir: storybook-static
key_page_tag: key-page
visual_command: pnpm exec playwright test --project=visual --pass-with-no-tests
base_ref: origin/main
protected_in_feature_changes:
  - ui/visual/**
  - ui/violations/**
  - .ui-skills/**
  - .oxlintrc.json
  - .storybook/**
  - vite.config.ts
  - playwright.config.ts
  - terrazzo.config.ts
  - tsconfig*.json
  - package.json
  - pnpm-lock.yaml
  - pnpm-workspace.yaml
  - tests/visual/**
  - tools/**
  - /.github/**
  - /plugins/ui-skills/scripts/**
ci_only_levels: [slow]
level_budget_seconds: {fast: 120}
# How deep each level goes (principle 18). On the integration branch, and on a change going into a promotion
# branch, every level runs in full. Elsewhere the levels in changed_levels run only the parts the change reaches.
integration_branch: main
promotion_branches: []
changed_levels: [slow]
# Paths no part needs. Any other path that no part lists in `when` makes the whole level run.
unchecked_paths: ['**/*.md', docs/**, .agents/**, .claude/**, .gitignore, skills-lock.json, /*.md, /LICENSE, /site/**,
  /plugins/ui-skills/*.md, /plugins/ui-skills/LICENSE, /plugins/ui-skills/docs/**, /plugins/ui-skills/agents/**,
  /plugins/ui-skills/skills/*/SKILL.md, /plugins/ui-skills/skills/*/references/**,
  /plugins/ui-skills/skills/*/assets/**, /plugins/ui-skills/evals/**, /drafts/**, /plugins/ui-skills/filierai.yml, /plugins/ui-skills/.claude-plugin/**]
# A part is installed from its `step` on. It runs when the change touches a path in its `when`, or always without `when`; it also runs the parts in
# its `needs`. With --changed, `changed` replaces `run`: {files} becomes the changed files that match `files`
# (`run` is used when a changed file does not match), {base} the base of the change.
levels:
  fast:
    - {part: tailoring, step: 1, run: node .ui-skills/scripts/ui-check.mjs tailoring}
    - {part: toolchain, step: 2, run: node .ui-skills/scripts/ui-check.mjs toolchain}
    - part: tokens
      step: 1
      run: node .ui-skills/scripts/check-tokens.mjs
      when: [tokens/**, '{tokens_out}/**', terrazzo.config.ts, package.json, pnpm-lock.yaml]
    - part: lint
      step: 1
      run: pnpm exec oxlint --deny-warnings
      changed: pnpm exec oxlint --deny-warnings {files}
      files: ['**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs']
      when: ['**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs', .oxlintrc.json, package.json, pnpm-lock.yaml]
    - part: ui-lint
      step: 1
      run: node .ui-skills/scripts/ui-check.mjs ui-lint
      changed: node .ui-skills/scripts/ui-check.mjs ui-lint {files}
      files: ['**/*.css', '**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs', '**/*.cjs']
      when: ['{source_dir}/**', '{prototype_dir}/**', tests/**, .storybook/**, ui/violations/**, '*.html', '*.css', '*.ts', '*.tsx', '*.js', '*.jsx', '*.mjs']
    - part: types
      step: 1
      run: pnpm exec tsc -b
      when: ['**/*.ts', '**/*.tsx', 'tsconfig*.json', package.json, pnpm-lock.yaml]
    - part: coverage
      step: 1
      run: node .ui-skills/scripts/ui-check.mjs coverage
      when: ['{kit_dir}/**', '{features_dir}/**', '{contracts_dir}/**', '{proposals_dir}/**', '{matrices_dir}/**', ui/violations/**, api/**]
    - part: api-types
      step: 2
      run: node .ui-skills/scripts/ui-check.mjs api-types
      when: [api/**, '{data_dir}/**', tools/api-types/**, package.json, pnpm-lock.yaml]
    - {part: diff, step: 1, run: node .ui-skills/scripts/ui-check.mjs diff}
    - {part: references, step: 1, run: node .ui-skills/scripts/ui-check.mjs references}
    - part: stories
      step: 2
      run: pnpm exec vitest run --project=storybook
      changed: pnpm exec vitest run --project=storybook --changed {base} --passWithNoTests
      when: ['{source_dir}/**', .storybook/**, tokens/**, '*.ts', package.json, pnpm-lock.yaml]
  slow:
    - part: build
      step: 3
      run: pnpm run build && pnpm run build-storybook --quiet
      when: ['{source_dir}/**', .storybook/**, tokens/**, index.html, public/**, '*.ts', 'tsconfig*.json', package.json, pnpm-lock.yaml]
    - part: visual
      step: 3
      run: node .ui-skills/scripts/ui-check.mjs visual
      when: ['{source_dir}/**', .storybook/**, tokens/**, ui/visual/**, tests/visual/**, playwright.config.ts, package.json, pnpm-lock.yaml]
      needs: [build]
    - part: e2e
      step: 3
      run: pnpm exec playwright test --project=e2e
      when: ['{source_dir}/**', tests/e2e/**, index.html, public/**, '*.ts', package.json, pnpm-lock.yaml]
      needs: [build]
---

# ui-check tailoring

Checks of this project, in two levels. Written by the ui-check skill; scripts read only its front matter.

## Notes

- Step 3 of 3: tokens and lint, Storybook with the state matrices and the fast level, visual references and the
  slow level.
- The slow level runs only in CI: visual references are rendered there, in a pinned browser image.
- On a pull request into `main` the slow level runs only the parts the change reaches; on `main` it runs in full.
  A defect that a full run finds after a reduced one passed is a scope miss: add its path to the `when` of the
  part that found it.
