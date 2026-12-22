import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { test } from 'node:test'
import { combine } from '../lib/outcome.mjs'
import { findingsBlock } from '../lib/report.mjs'
import { project, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root, args, env = {}) =>
  spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, CI: '', GITHUB_STEP_SUMMARY: '', ...env } })

test('outcomes combine: a failure fails, a part not run is never green', () => {
  assert.equal(combine(['pass', 'pass']), 'pass')
  assert.equal(combine(['pass', 'not-run']), 'not-run')
  assert.equal(combine(['not-run', 'fail']), 'fail')
})

test('a level gives one outcome from its parts', () => {
  const level = (parts) => project({}, { ...SETTINGS, levels: { fast: parts }, ci_only_levels: ['slow'] })
  const pass = { part: 'a', run: 'node -e "process.exit(0)"' }
  const notRun = { part: 'b', run: 'node -e "process.exit(3)"' }
  const fail = { part: 'c', run: 'node -e "process.exit(1)"' }
  assert.equal(run(level([pass]), ['level', 'fast']).status, 0)
  assert.equal(run(level([pass, notRun]), ['level', 'fast']).status, 3)
  assert.equal(run(level([notRun, fail]), ['level', 'fast']).status, 1)
})

test('a level that runs only in CI is not run elsewhere', () => {
  const root = project({}, { ...SETTINGS, levels: { slow: [{ part: 'a', run: 'node -e "process.exit(0)"' }] }, ci_only_levels: ['slow'] })
  assert.equal(run(root, ['level', 'slow']).status, 3)
  assert.equal(run(root, ['level', 'slow'], { CI: 'true' }).status, 0)
})

test('a missing setting makes the check not run, not pass', () => {
  const root = project({}, { source_dir: 'src' })
  const result = run(root, ['coverage'])
  assert.equal(result.status, 3)
  assert.match(result.stderr, /setting "kit_dir" is missing/)
})

test('visual references cannot be written outside the references workflow', () => {
  const root = project({ 'storybook-static/index.json': '{"entries": {}}' }, { ...SETTINGS, key_page_tag: 'key-page', storybook_static_dir: 'storybook-static', visual_command: 'true' })
  assert.equal(run(root, ['visual', '--update']).status, 2)
  assert.equal(run(root, ['visual', '--update'], { CI: 'true' }).status, 2)
})

test('the ratchet fails on a new violation and passes once frozen', () => {
  const root = project({ 'src/a.css': '.a { color: #fff; }', 'ui/violations/baseline.json': '{"version": 1, "counts": {}}' })
  assert.equal(run(root, ['ui-lint']).status, 1)
  assert.equal(run(root, ['ui-lint', '--update-baseline']).status, 0)
  assert.equal(run(root, ['ui-lint']).status, 0)
})

test('ui-lint on given files judges only those files against the baseline', () => {
  const baseline = { version: 1, counts: { 'src/a.css': { 'UI-T3': 1 }, 'src/c.css': { 'UI-T3': 2 } } }
  const root = project({
    'src/a.css': '.a { color: #fff; }',
    'src/b.css': '.b { color: #000; }',
    'ui/violations/baseline.json': JSON.stringify(baseline),
  })
  const onlyA = run(root, ['ui-lint', 'src/a.css'])
  assert.equal(onlyA.status, 0)
  assert.doesNotMatch(onlyA.stdout, /can be lowered/)
  assert.equal(run(root, ['ui-lint', 'src/b.css']).status, 1)
  assert.equal(run(root, ['ui-lint', '--update-baseline', 'src/a.css']).status, 2)
})

test('an unknown command is a usage error', () => {
  assert.equal(run(project(), ['nope']).status, 2)
})

test('the findings block follows the reviewer report format', () => {
  const block = findingsBlock([{ rule: 'UI-K3', where: 'ui/contracts/button.md:1', severity: 'high', message: '' }], ['visual'])
  assert.match(block, /- \{n: 1, source: check, severity: high, rule: UI-K3, where: "ui\/contracts\/button.md:1", waived_by: null\}/)
  assert.match(block, /verdict: \{high: 1, medium: 0, low: 0\}/)
  assert.match(block, /not_run: \["visual"\]/)
})
