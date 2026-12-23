// The three steps of the setup: each one works without the next, and the report says where the project is.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { test } from 'node:test'
import { project, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root, args, env = {}) =>
  spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, CI: '', GITHUB_STEP_SUMMARY: '', ...env } })
const own = (command) => `node ${JSON.stringify(CLI)} ${command}`
const EMPTY_BASELINE = { 'ui/violations/baseline.json': '{"version": 1, "counts": {}}' }
const levels = {
  fast: [
    { part: 'tailoring', step: 1, run: own('tailoring') },
    { part: 'ui-lint', step: 1, run: own('ui-lint') },
    { part: 'toolchain', step: 2, run: own('toolchain') },
    { part: 'coverage', step: 1, run: own('coverage') },
  ],
  slow: [{ part: 'visual', step: 3, run: own('visual') }],
}
const atStep = (step, files = {}) => project({ ...EMPTY_BASELINE, ...files }, { ...SETTINGS, step, storybook_major: 11, levels })

test('at step 1 the fast level passes without Storybook, contracts or matrices', () => {
  const root = atStep(1, { 'src/features/orders/Orders.tsx': 'export const Orders = () => null\n' })
  const result = run(root, ['level', 'fast'])
  assert.equal(result.status, 0, result.stderr)
  assert.match(result.stdout, /step 1 of 3/)
  assert.match(result.stdout, /\| toolchain \| not installed \(step 2\) \|/)
})

test('at step 2 the parts of step 2 run', () => {
  const root = atStep(2, { 'src/features/orders/Orders.tsx': 'export const Orders = () => null\n' })
  const result = run(root, ['level', 'fast'])
  assert.equal(result.status, 1)
  assert.match(result.stderr, /feature without a state matrix/)
})

test('a level none of whose parts is installed is not run', () => {
  const result = run(atStep(2), ['level', 'slow'], { CI: 'true' })
  assert.equal(result.status, 3)
  assert.match(result.stdout, /the slow level starts at step 3/)
})

test('without a step every part runs, as before', () => {
  const root = project(EMPTY_BASELINE, { ...SETTINGS, levels: { fast: [{ part: 'a', step: 3, run: 'node -e "process.exit(1)"' }] } })
  assert.equal(run(root, ['level', 'fast']).status, 1)
})

test('a step outside 1 to 3 is not run', () => {
  const result = run(atStep('two'), ['level', 'fast'])
  assert.equal(result.status, 3)
  assert.match(result.stderr, /"step" must be 1, 2 or 3/)
})
