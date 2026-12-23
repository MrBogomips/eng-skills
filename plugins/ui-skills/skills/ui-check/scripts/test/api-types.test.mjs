// Types of the API, generated from its contract and compared with the committed ones.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { project, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root) => spawnSync(process.execPath, [CLI, 'api-types'], { cwd: root, encoding: 'utf8' })
const COPY = `node -e "require('fs').copyFileSync('api/openapi.yaml', process.argv[1])" {out}`
const make = (types, settings = {}) =>
  project({ 'api/openapi.yaml': 'v2\n', ...(types === null ? {} : { 'src/data/api.d.ts': types }) },
    { ...SETTINGS, api_contract: 'api/openapi.yaml', api_types: 'src/data/api.d.ts', api_types_command: COPY, ...settings })

test('committed types equal to the generated ones pass', () => {
  assert.equal(run(make('v2\n')).status, 0)
})

test('types behind the contract fail, and the committed file is left alone', () => {
  const root = make('v1\n')
  const result = run(root)
  assert.equal(result.status, 1)
  assert.match(result.stderr, /UI-C6/)
  assert.equal(readFileSync(path.join(root, 'src/data/api.d.ts'), 'utf8'), 'v1\n')
})

test('missing types fail', () => {
  assert.equal(run(make(null)).status, 1)
})

test('a generator that fails, or writes nothing, is not run', () => {
  assert.equal(run(make('v2\n', { api_types_command: 'node -e "process.exit(1)" {out}' })).status, 3)
  assert.equal(run(make('v2\n', { api_types_command: 'node -e "" {out}' })).status, 3)
})

test('no contract, a missing contract or a command without {out} is not run', () => {
  assert.equal(run(make('v2\n', { api_contract: null })).status, 3)
  assert.equal(run(make('v2\n', { api_contract: 'api/none.yaml' })).status, 3)
  assert.equal(run(make('v2\n', { api_types_command: 'true' })).status, 3)
})
