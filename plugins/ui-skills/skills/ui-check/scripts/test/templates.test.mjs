// The files ui-setup installs equal those the trial project runs, so that the trial's CI proves them.
// Run from the trial project's folder.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { parseYaml } from '../lib/project.mjs'

const assets = path.join(import.meta.dirname, '..', '..', '..', 'ui-setup', 'assets')
const asset = (rel) => readFileSync(path.join(assets, rel), 'utf8')
const trial = (rel) => readFileSync(path.join(process.cwd(), rel), 'utf8')

const SAME = {
  'storybook/main.ts': '.storybook/main.ts',
  'storybook/preview.tsx': '.storybook/preview.tsx',
  'vite.config.ts': 'vite.config.ts',
  'playwright.config.ts': 'playwright.config.ts',
  'oxlintrc.json': '.oxlintrc.json',
  'tests/visual/stories.spec.ts': 'tests/visual/stories.spec.ts',
  'tests/e2e/page.spec.ts': 'tests/e2e/app.spec.ts',
  'api-types/package.json': 'tools/api-types/package.json',
}

test('the templates equal the files of the trial project', () => {
  for (const [template, file] of Object.entries(SAME)) assert.equal(asset(template), trial(file), template)
})

test('the token compiler template differs from the trial only in its contrast pairs', () => {
  const withoutPairs = (text) => text.replace(/ *\/\/ One pair.*\n/, '').replace(/pairs: \[[\s\S]*?\],\n/, '')
  assert.equal(withoutPairs(asset('terrazzo.config.ts')), withoutPairs(trial('terrazzo.config.ts')))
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
