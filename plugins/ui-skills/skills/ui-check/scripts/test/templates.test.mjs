// The files ui-setup installs equal those the trial project runs, so that the trial's CI proves them.
// Run from the trial project's folder.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { parseYaml } from '../lib/project.mjs'
import { project, SETTINGS } from './helpers.mjs'

const assets = path.join(import.meta.dirname, '..', '..', '..', 'ui-setup', 'assets')
const asset = (rel) => readFileSync(path.join(assets, rel), 'utf8')
const trial = (rel) => readFileSync(path.join(process.cwd(), rel), 'utf8')

const SAME = {
  'storybook/main.ts': '.storybook/main.ts',
  'storybook/preview.tsx': '.storybook/preview.tsx',
  'vite.config.ts': 'vite.config.ts',
  'playwright/playwright.config.ts': 'playwright.config.ts',
  'oxlintrc.json': '.oxlintrc.json',
  'playwright/visual/stories.spec.ts': 'tests/visual/stories.spec.ts',
  'playwright/e2e/page.spec.ts': 'tests/e2e/app.spec.ts',
  'api-types/package.json': 'tools/api-types/package.json',
}

test('the templates equal the files of the trial project', () => {
  for (const [template, file] of Object.entries(SAME)) assert.equal(asset(template), trial(file), template)
})

test('the token templates compile, and pass the token check as they are', () => {
  const files = ['terrazzo.config.ts', 'tokens/tokens.resolver.json', 'tokens/base.tokens.json']
  const root = project(Object.fromEntries(files.map((f) => [f, asset(f)])), { ...SETTINGS, tokens_resolver: 'tokens/tokens.resolver.json' })
  const git = (...args) => execFileSync('git', args, { cwd: root, stdio: 'pipe' })
  const check = () => spawnSync(process.execPath, [path.join(import.meta.dirname, '..', 'check-tokens.mjs')], { cwd: root, encoding: 'utf8' })
  git('init', '-q')
  assert.equal(check().status, 1, 'outputs not committed yet')
  git('add', 'src/tokens')
  const result = check()
  assert.equal(result.status, 0, result.stderr)
  const css = readFileSync(path.join(root, 'src/tokens/tokens.css'), 'utf8')
  assert.match(css, /--color-text-default:/)
  assert.doesNotMatch(css, /color-scheme/)
})

test('the versions to install are the ones the trial project proves', () => {
  const { devDependencies } = JSON.parse(trial('package.json'))
  for (const [step, versions] of Object.entries(JSON.parse(asset('versions.json')))) {
    for (const [name, version] of Object.entries(versions)) assert.equal(version, devDependencies[name], `${step}: ${name}`)
  }
})

test('the workflow template uses the browser version of the visual tests, and writes in one job only', () => {
  const { jobs } = parseYaml(process.cwd(), asset('ci/ui-checks.yml'), 'ui-checks.yml')
  const { '@playwright/test': version } = JSON.parse(trial('package.json')).devDependencies
  for (const job of ['slow', 'visual-references']) assert.ok(jobs[job].container.includes(`:v${version}-`), job)
  assert.deepEqual(Object.keys(jobs).filter((j) => jobs[j].permissions), ['visual-references'])
})
