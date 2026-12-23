// What worked in 0.2.1 and must go on working, and gaps found by an independent reading before 0.3.0.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { namedColors } from '../lib/color-names.mjs'
import { checkErrorCodes } from '../lib/error-codes.mjs'
import { changedSince } from '../lib/git.mjs'
import { unitsOf } from '../lib/project.mjs'
import { expandWhen } from '../lib/selection.mjs'
import { checkToolchain } from '../lib/toolchain.mjs'
import { project, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root, args, env = {}) => {
  const { status, stdout, stderr } = spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, ...env } })
  return { status, text: stdout + stderr }
}

test('a color name is reported only where a color goes', () => {
  for (const css of [
    'a { mask-image: linear-gradient(black, transparent) }', 'a { -webkit-mask: linear-gradient(red, blue) }',
    `a { background: url("data:image/svg+xml,<g transform='rotate(45 8 8)'><path fill='white'/></g>") }`,
    `a { background: url("data:image/svg+xml;utf8,<path style='stroke: red; fill: white'/>") }`,
    'a::before { content: "a; color: red" }', ':root { --animation-enter: snow; --icon-name: tomato; --z-layer: orange }',
    'color-swatch:hover .red { margin: 0 }', 'a { background: url(img/red.png) }',
  ]) assert.deepEqual(namedColors(css).map((m) => m[0]), [], css)
  for (const css of ['a { color: red }', 'a{color:red', '--brand: tomato', 'a { background: url("x.png") red; }', ':root { --icon-color: tomato; }', 'a { &:hover { border: 1px solid red } }']) {
    assert.equal(namedColors(css).length, 1, css)
  }
})

const contract = (schemas) => ({ 'api/openapi.yaml': JSON.stringify({ openapi: '3.1.0', components: { schemas } }) })
const codes = (schemas, name) => checkErrorCodes(project(contract(schemas)), { ...SETTINGS, api_contract: 'api/openapi.yaml', api_error_schema: name }).findings.map((f) => f.where.split('#')[1])

test('the codes are read from constants, inherited fields and names with dots', () => {
  assert.deepEqual(codes({ E: { oneOf: [{ const: 'A' }, { const: 'B' }] } }, 'E'), ['A', 'B'])
  assert.deepEqual(codes({ Base: { properties: { code: { enum: ['A'] } } }, P: { allOf: [{ $ref: '#/components/schemas/Base' }, { type: 'object' }] } }, 'P.code'), ['A'])
  assert.deepEqual(codes({ Base: { properties: { code: { type: 'string' } } }, P: { allOf: [{ $ref: '#/components/schemas/Base' }, { properties: { code: { enum: ['A'] } } }] } }, 'P.code'), ['A'])
  assert.deepEqual(codes({ 'Acme.Api.ErrorCode': { enum: ['A'] } }, 'Acme.Api.ErrorCode'), ['A'])
  assert.deepEqual(codes({ 'Acme.Problem': { properties: { code: { enum: ['A'] } } } }, 'Acme.Problem.code'), ['A'])
})

test('a new code is found although an old frozen one got its state', () => {
  const settings = { ...SETTINGS, api_contract: 'api/openapi.yaml', api_error_schema: 'E' }
  const root = project({ ...contract({ E: { enum: ['OLD_A', 'OLD_B'] } }), 'src/kit/.keep': '', 'src/features/.keep': '' }, settings)
  assert.equal(run(root, ['ui-lint', '--update-baseline']).status, 0)
  assert.equal(run(root, ['coverage']).status, 0)
  writeFileSync(path.join(root, 'api/openapi.yaml'), contract({ E: { enum: ['OLD_B', 'PAYMENT_DECLINED'] } })['api/openapi.yaml'])
  const { status, text } = run(root, ['coverage'])
  assert.equal(status, 1)
  assert.match(text, /PAYMENT_DECLINED has no state/)
})

test('codes that cannot be read hide no other finding, and alone make the check not run', () => {
  const settings = { ...SETTINGS, api_contract: 'api/openapi.yaml', api_error_schema: 'Nothing' }
  const files = contract({ E: { enum: ['A'] } })
  assert.equal(run(project(files, settings), ['coverage']).status, 3)
  const { status, text } = run(project({ ...files, 'src/kit/Box/Box.tsx': 'export const Box = 1' }, settings), ['coverage'])
  assert.equal(status, 1)
  assert.match(text, /UI-K2/)
  assert.match(text, /error codes not compared/)
})

test('the baseline is written for a project that runs only the lint', () => {
  const { contracts_dir, proposals_dir, ...settings } = SETTINGS
  const { status, text } = run(project({ 'src/kit/Box/Box.tsx': 'export const Box = 1' }, settings), ['ui-lint', '--update-baseline'])
  assert.equal(status, 0, text)
  assert.match(text, /not read/)
})

test('references are judged against base_ref, also on a change into another branch', () => {
  const root = project({ 'src/a.ts': 'x\n' }, { ...SETTINGS, patterns_dir: 'ui/patterns', base_ref: 'main' })
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@example.com', ...args], { cwd: root, encoding: 'utf8' }).trim()
  git('init', '-q', '-b', 'main')
  git('add', 'package.json')
  git('commit', '-qm', 'first')
  git('branch', 'release')
  git('add', 'src')
  git('commit', '-qm', 'second')
  execFileSync('mkdir', ['-p', path.join(root, 'ui/patterns')])
  writeFileSync(path.join(root, 'ui/patterns/p.md'), `---\npattern: p\nreference: src/a.ts:1\ncommit: ${git('rev-parse', 'HEAD')}\n---\n`)
  writeFileSync(path.join(root, 'ui/patterns/notes.md'), '# Notes\n')
  const { status, text } = run(root, ['references'], { UI_CHECK_BASE: 'release' })
  assert.equal(status, 0, text)
  assert.match(text, /notes\.md has no front matter/)
  assert.equal(changedSince(root, 'HEAD', 'src/[a].ts'), false)
  writeFileSync(path.join(root, 'src/a.ts'), 'y\n')
  assert.equal(changedSince(root, 'HEAD', 'src/[a].ts'), false)
  assert.equal(changedSince(root, 'HEAD', 'src/a.ts'), true)
})

test('a folder whose script has its name is a component; one of helpers is not', () => {
  const root = project({ 'src/kit/Icon/Icon.ts': '', 'src/kit/hooks/use.ts': '' })
  assert.deepEqual(unitsOf(root, 'src/kit').map((u) => u.id), ['Icon'])
})

test('a when may be one string, and braces that name no setting stay', () => {
  assert.deepEqual(expandWhen([{ when: 'tokens/**' }, { when: ['{app}/**', '{kit_dir}/**'] }], SETTINGS).map((p) => p.when), [['tokens/**'], ['{app}/**', 'src/kit/**']])
})

test('only an imported a11y is a warning; one turned off or left out still fails', () => {
  const check = (text) => {
    const { findings, notes } = checkToolchain(project({ '.storybook/preview.tsx': text }), { ...SETTINGS, storybook_major: 11 })
    return [findings.length, /imports its a11y/.test(notes.join())]
  }
  const warned = ["import { a11y } from './a11y'\nexport default { parameters: { a11y } }", "import strict from './strict'\nexport default { parameters: { controls: {}, a11y: strict, layout: 'x' } }"]
  for (const text of warned) assert.deepEqual(check(text), [0, true], text)
  const passes = ["export default { parameters: { a11y: { // {\n test: 'error' } } }", "const a11y = { test: 'error' }\nexport default { parameters: { a11y } }"]
  for (const text of passes) assert.deepEqual(check(text), [0, false], text)
  const fails = [
    "export default { parameters: { a11y: { test: 'todo' } } }", 'export default { parameters: {} }', 'export default { parameters: { a11y: false } }',
    "import a11y from '@storybook/addon-a11y'\nexport default { parameters: { controls: {} }, addons: [a11y, docs] }",
    "const a11y = { test: 'todo' }\nexport default { parameters: { a11y } }",
  ]
  for (const text of fails) assert.deepEqual(check(text), [1, false], text)
})

test('rewriting the baseline keeps the frozen counts of what could not be read', () => {
  const baseline = 'ui/violations/baseline.json'
  const frozen = { version: 1, counts: { 'src/kit/Box': { 'UI-K1': 1, 'UI-K2': 1 }, 'api/openapi.yaml#A': { 'UI-C8': 1 }, 'src/old.css': { 'UI-T3': 2 } } }
  const update = (files, settings) => {
    const root = project({ [baseline]: JSON.stringify(frozen), 'src/kit/Box/Box.tsx': 'export const Box = 1', ...files }, settings)
    assert.equal(run(root, ['ui-lint', '--update-baseline']).status, 0)
    return JSON.parse(readFileSync(path.join(root, baseline), 'utf8')).counts
  }
  const kept = { 'api/openapi.yaml#A': { 'UI-C8': 1 }, 'src/kit/Box': { 'UI-K1': 1, 'UI-K2': 1 } }
  assert.deepEqual(update({ 'ui/contracts/box.md': '---\na: [\n---\n' }, SETTINGS), kept)
  assert.deepEqual(update(contract({}), { ...SETTINGS, api_contract: 'api/openapi.yaml', api_error_schema: 'Gone' }), kept)
})

test('a base_ref that only the remote has is found there', () => {
  const root = project({}, { ...SETTINGS, patterns_dir: 'ui/patterns', base_ref: 'main' })
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@example.com', ...args], { cwd: root, encoding: 'utf8' }).trim()
  git('init', '-q', '-b', 'topic')
  git('add', 'package.json')
  git('commit', '-qm', 'first')
  git('update-ref', 'refs/remotes/origin/main', 'HEAD')
  execFileSync('mkdir', ['-p', path.join(root, 'ui/patterns')])
  writeFileSync(path.join(root, 'ui/patterns/p.md'), `---\npattern: p\nreference: package.json:1\ncommit: ${git('rev-parse', 'HEAD')}\n---\n`)
  const { status, text } = run(root, ['references'])
  assert.equal(status, 0, text)
})
