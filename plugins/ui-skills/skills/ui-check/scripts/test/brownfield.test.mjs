// Existing components and screens: frozen while nobody touches them, found when they are flat files in a folder.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { loadSettings } from '../lib/project.mjs'
import { guardChange } from '../lib/diff-guard.mjs'
import { project, rulesOf, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root, args) => spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, CI: '', GITHUB_STEP_SUMMARY: '' } })
const FLAT = { ...SETTINGS, step: 2, kit_dir: 'src/components', features_dir: 'src/pages' }
const FILES = {
  'ui/violations/baseline.json': '{"version": 1, "counts": {}}',
  'src/components/Button.tsx': 'export const Button = () => null\n',
  'src/components/Button.css': '.kit-button { margin: 0; }\n',
  'src/pages/PlotsPage.tsx': 'export const PlotsPage = () => null\n',
  'src/pages/usePlots.ts': 'export const usePlots = () => null\n',
}

test('components and screens that are files of a flat folder need a contract and a matrix', () => {
  const result = run(project(FILES, FLAT), ['coverage'])
  assert.equal(result.status, 1)
  assert.match(result.stderr, /kit component Button has no contract/)
  assert.match(result.stderr, /src\/pages\/PlotsPage\.tsx.*feature without a state matrix/)
  assert.doesNotMatch(result.stderr, /usePlots/)
})

test('the baseline freezes the missing contracts and matrices, and a new one fails', () => {
  const root = project(FILES, FLAT)
  assert.equal(run(root, ['ui-lint', '--update-baseline']).status, 0)
  const { counts } = JSON.parse(readFileSync(path.join(root, 'ui/violations/baseline.json'), 'utf8'))
  assert.deepEqual(counts, { 'src/components/Button.tsx': { 'UI-K1': 1, 'UI-K2': 1 }, 'src/pages/PlotsPage.tsx': { 'UI-C2': 1 } })
  assert.equal(run(root, ['coverage']).status, 0)
  const lint = run(root, ['ui-lint'])
  assert.equal(lint.status, 0)
  assert.doesNotMatch(lint.stdout, /can be lowered/)

  const more = project({ ...FILES, 'src/components/Badge.tsx': 'export const Badge = () => null\n', 'ui/violations/baseline.json': JSON.stringify({ version: 1, counts }) }, FLAT)
  const result = run(more, ['coverage'])
  assert.equal(result.status, 1)
  assert.match(result.stderr, /Badge/)
  assert.doesNotMatch(result.stderr, /kit component Button/)
})

test('at step 1 a new kit component needs an approved proposal, and the existing ones are frozen', () => {
  const settings = { ...FLAT, step: 1 }
  const root = project(FILES, settings)
  assert.equal(run(root, ['ui-lint', '--update-baseline']).status, 0)
  const baseline = readFileSync(path.join(root, 'ui/violations/baseline.json'), 'utf8')
  assert.deepEqual(JSON.parse(baseline).counts, { 'src/components/Button.tsx': { 'UI-K1': 1 } })
  assert.equal(run(root, ['coverage']).status, 0)
  const added = { ...FILES, 'src/components/IconButton.tsx': 'export const IconButton = () => null\n', 'ui/violations/baseline.json': baseline }
  const result = run(project(added, settings), ['coverage'])
  assert.equal(result.status, 1)
  assert.match(result.stderr, /UI-K1 \| `src\/components\/IconButton\.tsx`/)
  const proposal = '---\ncomponent: icon-button\nclosest: button\napproved_by: owner\napproved_on: 2026-12-08\n---\n'
  assert.equal(run(project({ ...added, 'ui/proposals/icon-button.md': proposal }, settings), ['coverage']).status, 0)
  assert.equal(run(project({ ...added, 'ui/proposals/icon-button.md': proposal.replace('owner', '') }, settings), ['coverage']).status, 1)
})

test('an incomplete matrix is never frozen', () => {
  const root = project({ ...FILES, 'ui/features/PlotsPage/states.md': '---\npath: composition\nstates: []\n---\n' }, FLAT)
  run(root, ['ui-lint', '--update-baseline'])
  assert.equal(run(root, ['coverage']).status, 1)
})

test('changing a frozen screen asks for its matrix from step 2, and protects the checks at every step', () => {
  const files = ['src/pages/PlotsPage.css', 'ui/violations/baseline.json']
  const at = (step) => {
    const root = project(FILES, { ...FLAT, step })
    return rulesOf(guardChange(root, loadSettings(root), files).findings)
  }
  assert.deepEqual(at(1), ['UI-D2'])
  assert.deepEqual(at(2), ['UI-C2', 'UI-D2'])
})
