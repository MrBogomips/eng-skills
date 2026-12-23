// Every error code of the API contract has a state in some matrix, and matrices name only declared codes.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { FREEZABLE } from '../lib/coverage.mjs'
import { checkErrorCodes } from '../lib/error-codes.mjs'
import { NotRunError } from '../lib/outcome.mjs'
import { project, SETTINGS } from './helpers.mjs'

const S = { ...SETTINGS, api_contract: 'api/openapi.yaml', api_error_schema: 'ErrorCode' }
const CONTRACT = `openapi: 3.1.0
components:
  schemas:
    ErrorCode: { type: string, enum: [GONE, BUSY] }
    Problem:
      type: object
      properties:
        code: { $ref: '#/components/schemas/ErrorCode' }
        reason: { type: string, enum: [GONE, BUSY] }
`
const matrix = (...codes) => `---\npath: composition\nstates:\n  - {id: a, story: A.stories.tsx#A, errors: [${codes.join(', ')}]}\n  - {id: b, story: A.stories.tsx#B}\n---\n`
const found = (files, settings = S) => checkErrorCodes(project({ 'api/openapi.yaml': CONTRACT, ...files }), settings).findings.map((f) => `${f.rule} ${f.where} ${f.message}`)

test('the codes of all the matrices together cover the contract', () => {
  assert.deepEqual(found({ 'ui/features/a/states.md': matrix('GONE'), 'ui/features/b/states.md': matrix('BUSY', 'GONE') }), [])
  const missing = found({ 'ui/features/a/states.md': matrix('GONE') })
  assert.equal(missing.length, 1)
  assert.match(missing[0], /^UI-C8 api\/openapi\.yaml:4 error code BUSY /)
})

test('a code no screen can meet is listed in the tailoring, and only while the contract has it', () => {
  const files = { 'ui/features/a/states.md': matrix('GONE') }
  assert.deepEqual(found(files, { ...S, api_errors_without_state: ['BUSY'] }), [])
  assert.match(found(files, { ...S, api_errors_without_state: ['BUSY', 'OLD'] }).join(), /OLD/)
})

test('a code the contract does not declare is found where it is written', () => {
  assert.match(found({ 'ui/features/a/states.md': matrix('GONE', 'BUSY', 'OLD') }).join(), /^UI-C8 ui\/features\/a\/states\.md:1 .*OLD/)
})

test('the codes are found through a field and through references', () => {
  for (const name of ['Problem.code', 'Problem.reason']) assert.equal(found({}, { ...S, api_error_schema: name }).length, 2, name)
  for (const name of ['Nothing', 'Problem', 'Problem.other']) assert.throws(() => found({}, { ...S, api_error_schema: name }), NotRunError, name)
})

test('only the absence of a state can be frozen, and without the setting nothing is judged', () => {
  const { findings } = checkErrorCodes(project({ 'api/openapi.yaml': CONTRACT, 'ui/features/a/states.md': matrix('OLD') }), S)
  assert.deepEqual(findings.map((f) => Boolean(f.absent)), [true, true, false])
  assert.ok(FREEZABLE.has('UI-C8'))
  for (const settings of [{ ...S, api_error_schema: null }, SETTINGS]) {
    const result = checkErrorCodes(project(), settings)
    assert.deepEqual(result.findings, [])
    assert.match(result.notes.join(), /api_error_schema/)
  }
})
