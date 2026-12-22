import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { guardChange, toProjectPaths } from '../lib/diff-guard.mjs'
import { changedFiles, projectPrefix } from '../lib/git.mjs'
import { NotRunError } from '../lib/outcome.mjs'
import { loadSettings } from '../lib/project.mjs'
import { project, rulesOf } from './helpers.mjs'

const matrix = (p) => `---\nfeature: orders\npath: ${p}\napproved_by: x\napproved_on: 2026-12-08\nstates: []\n---\n`

const guard = (declared, files) => {
  const root = project(declared ? { 'ui/features/orders/states.md': matrix(declared) } : {})
  return guardChange(root, loadSettings(root), files)
}

test('a composition feature that touches the kit fails', () => {
  const r = guard('composition', ['src/features/orders/Orders.tsx', 'src/kit/Button/Button.css'])
  assert.equal(r.path, 'component')
  assert.deepEqual(rulesOf(r.findings), ['UI-C1'])
})

test('a composition feature within the application passes', () => {
  const r = guard('composition', ['src/features/orders/Orders.tsx', 'ui/features/orders/states.md'])
  assert.deepEqual(r.findings, [])
  assert.equal(r.path, 'composition')
})

test('a component feature may touch the kit and its contracts', () => {
  const r = guard('component', ['src/features/orders/Orders.tsx', 'src/kit/Alert/Alert.tsx', 'ui/contracts/alert.md'])
  assert.deepEqual(r.findings, [])
})

test('a feature change that touches protected files fails, inside and outside the project', () => {
  const r = guard('component', ['src/features/orders/Orders.tsx', '.oxlintrc.json', 'ui/violations/baseline.json', '/.github/workflows/ci.yml'])
  assert.deepEqual(rulesOf(r.findings), ['UI-D2', 'UI-D2', 'UI-D2'])
})

test('a feature without a matrix has no declared path', () => {
  assert.deepEqual(rulesOf(guard(null, ['src/features/orders/Orders.tsx']).findings), ['UI-C2'])
})

test('a change that is not a feature may touch configuration', () => {
  assert.deepEqual(guard(null, ['.oxlintrc.json', 'src/kit/Button/Button.tsx']).findings, [])
})

test('visual references travel alone', () => {
  assert.deepEqual(guard(null, ['ui/visual/kit-button--primary.png']).findings, [])
  assert.deepEqual(rulesOf(guard(null, ['ui/visual/kit-button--primary.png', 'src/kit/Button/Button.css']).findings), ['UI-D1'])
})

test('paths outside the project keep their repository path', () => {
  assert.deepEqual(toProjectPaths(['trial/src/a.ts', '.github/ci.yml'], 'trial'), ['src/a.ts', '/.github/ci.yml'])
  assert.deepEqual(toProjectPaths(['src/a.ts'], ''), ['src/a.ts'])
})

test('changed files include commits, edits and untracked files against the merge base', () => {
  const root = project({ 'app/src/a.ts': 'a' })
  const git = (...args) => execFileSync('git', args, { cwd: root, stdio: 'pipe' })
  git('init', '-q', '-b', 'main')
  git('-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '.')
  git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base')
  git('checkout', '-qb', 'feature')
  writeFileSync(path.join(root, 'app/src/a.ts'), 'b')
  writeFileSync(path.join(root, 'app/src/new.ts'), 'n')
  const app = path.join(root, 'app')
  assert.equal(projectPrefix(app), 'app')
  assert.deepEqual(changedFiles(app, 'main'), ['app/src/a.ts', 'app/src/new.ts'])
  assert.throws(() => changedFiles(app, 'no-such-branch'), NotRunError)
})
