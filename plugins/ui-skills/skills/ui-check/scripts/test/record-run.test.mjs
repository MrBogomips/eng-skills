// The event of a skill's own run.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { PLUGIN } from '../lib/trace.mjs'

const RECORD = path.join(import.meta.dirname, '..', '..', '..', '..', 'scripts', 'record-run.mjs')
const folder = () => path.join(mkdtempSync(path.join(tmpdir(), 'ui-run-')), 'traces')
const run = (dir, ...args) => spawnSync(process.execPath, [RECORD, ...args], { encoding: 'utf8', env: { ...process.env, HARNESS_TRACE_DIR: dir } })
const START = '2026-12-10T09:30:00Z'
const end = (dir, extra = {}) => {
  const values = { skill: 'ui-tokens', started: START, outcome: 'ok', ...extra }
  return run(dir, 'end', ...Object.entries(values).flatMap(([k, v]) => [`--${k}`, v]))
}

test('start prints a time only when there is a folder for traces', () => {
  assert.match(run(folder(), 'start', '--skill', 'ui-tokens').stdout, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\n$/)
  assert.equal(run('', 'start', '--skill', 'ui-tokens').stdout, '')
  assert.equal(run('relative', 'start', '--skill', 'ui-tokens').stdout, '')
})

test('end writes one event that names the skill and no script', () => {
  const dir = folder()
  assert.equal(end(dir, { mode: 'step-1' }).status, 0)
  const event = JSON.parse(readFileSync(path.join(dir, 'ui-skills.jsonl'), 'utf8'))
  assert.ok(Number.isInteger(event.duration_ms) && event.duration_ms > 0)
  assert.deepEqual({ ...event, duration_ms: 0 }, { plugin: PLUGIN.name, version: PLUGIN.version, skill: 'ui-tokens', start: START, duration_ms: 0, outcome: 'ok', mode: 'step-1' })
})

test('a value that must not reach the trace drops the event and never fails', () => {
  for (const wrong of [{ skill: '../secret' }, { skill: 'no-such-skill' }, { outcome: 'great' }, { mode: 'two words' }, { started: 'now' }, { started: '2999-01-01T00:00:00Z' }]) {
    const dir = folder()
    const result = end(dir, wrong)
    assert.equal(result.status, 0)
    assert.match(result.stderr, /no trace written/)
    assert.equal(existsSync(dir), false, JSON.stringify(wrong))
  }
  assert.equal(run(folder(), 'pause').status, 0)
})
