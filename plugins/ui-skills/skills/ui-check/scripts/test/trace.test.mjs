import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { PLUGIN, traceOutcome, writeTrace } from '../lib/trace.mjs'
import { project, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root, args, env = {}) =>
  spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, CI: '', HARNESS_TRACE_DIR: '', GITHUB_STEP_SUMMARY: '', ...env } })
const traceDir = () => path.join(mkdtempSync(path.join(tmpdir(), 'ui-trace-')), 'traces')
const events = (dir) =>
  readFileSync(path.join(dir, `${PLUGIN.name}.jsonl`), 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l))

const EVENT = { plugin: PLUGIN.name, version: PLUGIN.version, script: 'skills/ui-check/scripts/ui-check.mjs', start: '2026-12-10T09:30:00.000Z', duration_ms: 3, outcome: 'ok' }

test('the plugin name and version in the traces equal the plugin manifest', (t) => {
  const manifest = path.join(import.meta.dirname, '..', '..', '..', '..', '.claude-plugin', 'plugin.json')
  if (!existsSync(manifest)) return t.skip('runs only from the plugin repository')
  const { name, version } = JSON.parse(readFileSync(manifest, 'utf8'))
  assert.deepEqual(PLUGIN, { name, version })
})

test('outcomes map to the trace vocabulary; not run is never ok', () => {
  assert.equal(traceOutcome(0), 'ok')
  assert.equal(traceOutcome(1), 'failed')
  assert.equal(traceOutcome(3), 'not_run')
  assert.equal(traceOutcome(2), 'not_run')
})

test('without the variable nothing is written and no file is created', () => {
  const dir = traceDir()
  assert.equal(writeTrace(EVENT, {}), false)
  assert.equal(writeTrace(EVENT, { HARNESS_TRACE_DIR: '' }), false)
  assert.equal(writeTrace(EVENT, { HARNESS_TRACE_DIR: 'relative/traces' }), false)
  assert.equal(existsSync(dir), false)
})

test('events are appended as LF-ended JSON lines, creating the folder', () => {
  const dir = traceDir()
  assert.equal(writeTrace(EVENT, { HARNESS_TRACE_DIR: dir }), true)
  assert.equal(writeTrace({ ...EVENT, outcome: 'failed' }, { HARNESS_TRACE_DIR: dir }), true)
  const text = readFileSync(path.join(dir, 'ui-skills.jsonl'), 'utf8')
  assert.ok(text.endsWith('}\n'))
  assert.doesNotMatch(text, /\r/)
  assert.deepEqual(events(dir).map((e) => e.outcome), ['ok', 'failed'])
})

test('a trace that cannot be written is dropped', () => {
  const blocker = path.join(mkdtempSync(path.join(tmpdir(), 'ui-trace-')), 'file')
  writeFileSync(blocker, 'not a folder')
  assert.equal(writeTrace(EVENT, { HARNESS_TRACE_DIR: blocker }), false)
})

test('a check run writes one event with its skill, script, times and outcome', () => {
  const dir = traceDir()
  const root = project()
  assert.equal(run(root, ['tailoring'], { HARNESS_TRACE_DIR: dir }).status, 0)
  assert.equal(run(root, ['coverage', 'x'], { HARNESS_TRACE_DIR: dir }).status, 0)
  const [first, second] = events(dir)
  assert.equal(first.plugin, 'ui-skills')
  assert.equal(first.skill, 'ui-check')
  assert.equal(first.script, 'skills/ui-check/scripts/ui-check.mjs')
  assert.equal(first.command, 'tailoring')
  assert.match(first.start, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z$/)
  assert.ok(Number.isInteger(first.duration_ms))
  assert.equal(first.outcome, 'ok')
  assert.equal(second.command, 'coverage')
})

test('a level event carries its parts as phases, and each part run writes its own event', () => {
  const dir = traceDir()
  const fail = { part: 'b', run: 'node -e "process.exit(1)"' }
  const inner = { part: 'a', run: `node ${JSON.stringify(CLI)} tailoring` }
  const root = project({}, { ...SETTINGS, levels: { fast: [inner, fail] } })
  assert.equal(run(root, ['level', 'fast'], { HARNESS_TRACE_DIR: dir }).status, 1)
  const all = events(dir)
  assert.deepEqual(all.map((e) => e.command), ['tailoring', 'level'])
  const level = all[1]
  assert.equal(level.outcome, 'failed')
  assert.deepEqual(level.phases.map((p) => [p.name, p.outcome]), [['a', 'ok'], ['b', 'failed']])
  assert.ok(level.phases.every((p) => Number.isInteger(p.duration_ms)))
})

test('tracing never changes the exit status or the output', () => {
  const root = project({ 'src/a.css': '.a { color: #fff; }', 'ui/violations/baseline.json': '{"version": 1, "counts": {}}' })
  const blocker = path.join(mkdtempSync(path.join(tmpdir(), 'ui-trace-')), 'file')
  writeFileSync(blocker, '')
  const plain = run(root, ['ui-lint'])
  const traced = run(root, ['ui-lint'], { HARNESS_TRACE_DIR: blocker })
  assert.equal(traced.status, plain.status)
  assert.equal(traced.stdout, plain.stdout)
  assert.equal(traced.stderr, plain.stderr)
  assert.equal(readdirSync(path.dirname(blocker)).length, 1)
})
