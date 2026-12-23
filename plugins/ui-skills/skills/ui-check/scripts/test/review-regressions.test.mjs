// Cases where a correct project was reported, or a violation went unseen.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { checkKit } from '../lib/coverage.mjs'
import { guardChange } from '../lib/diff-guard.mjs'
import { lintContext, lintCss, lintImports } from '../lib/lint.mjs'
import { unitsOf } from '../lib/project.mjs'
import { expandWhen } from '../lib/selection.mjs'
import { accessibilityFailsTests } from '../lib/toolchain.mjs'
import { project, rulesOf, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const SURVEY = path.join(import.meta.dirname, '..', '..', '..', 'ui-setup', 'scripts', 'survey.mjs')
const run = (root, script, args) => spawnSync(process.execPath, [script, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, CI: '', GITHUB_STEP_SUMMARY: '' } })
const COMPONENT = 'export const X = () => null\n'
const FLAT = { ...SETTINGS, step: 2, kit_dir: 'src/components', features_dir: 'src/pages' }

test('the accessibility setting is found after nested objects, and only at the first level', () => {
  assert.equal(accessibilityFailsTests("parameters: { a11y: { config: { rules: [{ id: 'x' }] }, test: 'error' } }"), true)
  assert.equal(accessibilityFailsTests("a11y: { options: { test: 'error' }, test: 'todo' }"), false)
  assert.equal(accessibilityFailsTests("a11y: { config: {} }, other: { test: 'error' }"), false)
})

test('a helper file beside a component does not take its place', () => {
  const root = project({ 'src/components/Button.context.tsx': COMPONENT, 'src/components/Button.tsx': COMPONENT })
  assert.deepEqual(unitsOf(root, 'src/components').map((u) => u.rel), ['src/components/Button.tsx'])
})

test('a subfolder counts only when it holds a component', () => {
  const root = project({
    'src/pages/__tests__/P.test.tsx': COMPONENT,
    'src/pages/hooks/useX.ts': 'export const useX = () => 1\n',
    'src/pages/orders/parts/Row.tsx': COMPONENT,
  }, FLAT)
  assert.deepEqual(unitsOf(root, 'src/pages').map((u) => u.id), ['orders'])
  assert.deepEqual(guardChange(root, FLAT, ['src/pages/__tests__/P.test.tsx', 'src/pages/hooks/useX.ts']).findings, [])
  assert.deepEqual(rulesOf(guardChange(root, FLAT, ['src/pages/orders/parts/Row.tsx']).findings), ['UI-C2'])
})

test('writing the contract of a frozen component asks for no proposal, before and after the baseline is lowered', () => {
  const contract = '---\ncomponent: button\nsource: src/components/Button.tsx\nvariants: []\nstates: []\nkeyboard: []\n---\n\n## Props\n\n## Events\n\n## Keyboard and focus\n'
  const root = project({ 'src/components/Button.tsx': COMPONENT, 'src/pages/.gitkeep': '', 'ui/contracts/.gitkeep': '' }, FLAT)
  assert.equal(run(root, CLI, ['ui-lint', '--update-baseline']).status, 0)
  writeFileSync(path.join(root, 'ui/contracts/button.md'), contract)
  assert.equal(run(root, CLI, ['coverage']).status, 0)
  assert.equal(run(root, CLI, ['ui-lint', '--update-baseline']).status, 0)
  const { counts } = JSON.parse(readFileSync(path.join(root, 'ui/violations/baseline.json'), 'utf8'))
  assert.deepEqual(counts, { 'src/components/Button.tsx': { 'UI-K1': 1 } })
  assert.equal(run(root, CLI, ['coverage']).status, 0)
})

test('with no kit class prefix no selector is a kit style', () => {
  for (const prefix of [[], '', ['']]) {
    assert.deepEqual(lintCss('src/a.css', '.plots { margin: 0; }', lintContext({ ...SETTINGS, kit_class_prefix: prefix })), [])
  }
})

test('the longest import alias wins, whatever the order', () => {
  const ctx = lintContext({ ...SETTINGS, import_aliases: { '@/': 'src/', '@/api/': 'src/data/' } })
  assert.deepEqual(rulesOf(lintImports('src/features/a/View.tsx', "import { x } from '@/api/client'", ctx)), ['UI-C4'])
})

test('a color name is a raw value where a color goes, and nowhere else', () => {
  const found = (css) => lintCss('src/a.css', css, lintContext(SETTINGS)).map((f) => f.message)
  assert.equal(found('.a { color: tomato; background: White url(red.png); border: 0 solid black }').length, 3)
  assert.deepEqual(found('.red { grid-area: tan; color: var(--red); background: url("white.png"); color: transparent; animation: gold }'), [])
  assert.deepEqual(found('.a { color: var(--color-red); border-color: currentColor; background: inherit }'), [])
})

test('the paths of a part follow the settings', () => {
  const [part] = expandWhen([{ part: 'coverage', when: ['{kit_dir}/**', 'ui/**'] }], { kit_dir: 'src/components/' })
  assert.deepEqual(part.when, ['src/components/**', 'ui/**'])
  assert.throws(() => expandWhen([{ part: 'coverage', when: ['{kit_dir}/**'] }], {}), /kit_dir/)
})

test('the survey counts what modifiers, typed calls and generic components hide', () => {
  const root = project({
    'src/a.css': ':root{--ok: #111}\n.btn--primary:hover { color: #ff0000; padding: 3px }\n',
    'src/a/B.tsx': COMPONENT,
    'src/a/C.tsx': "import { X } from './B'\nexport const Table = <T,>(props: Props<T>) => null\nconst a = axios.get<Plot[]>('/x')\nfetch('/y')\n",
  })
  for (const source of ['src', './src', '.']) {
    const { stdout } = run(root, SURVEY, ['--source', source])
    assert.match(stdout, /## Style variables \(1\)/, source)
    assert.match(stdout, /`#ff0000` \| 1/, source)
    assert.match(stdout, /## Calls to an API \(2\)/, source)
    assert.match(stdout, /\| Table \|/, source)
    assert.match(stdout, /\| X \| `src\/a\/B\.tsx:1` \| 1 \|/, source)
  }
})

test('a folder keeps its place when a file of the same name stands beside it', () => {
  const root = project({ 'src/kit/Button/Button.tsx': COMPONENT, 'src/kit/Button.tsx': COMPONENT })
  assert.deepEqual(unitsOf(root, 'src/kit').map((u) => u.rel), ['src/kit/Button'])
})

test('a folder of older JavaScript components counts, one of JavaScript helpers does not', () => {
  const root = project({ 'src/kit/Old/Old.js': 'module.exports = 1\n', 'src/kit/utils/format.js': 'module.exports = 1\n' })
  assert.deepEqual(unitsOf(root, 'src/kit').map((u) => u.id), ['Old'])
})

test('every contract of one source has its own proposal checked', () => {
  const contract = (name) => `---\ncomponent: ${name}\nsource: src/kit/Tabs.tsx\nvariants: []\nstates: []\nkeyboard: []\n---\n\n## Props\n\n## Events\n\n## Keyboard and focus\n`
  const root = project({
    'src/kit/Tabs.tsx': COMPONENT,
    'ui/contracts/a-tab.md': contract('tab'),
    'ui/contracts/tabs.md': contract('tabs'),
    'ui/proposals/tabs.md': '---\ncomponent: tabs\nclosest: none\napproved_by: owner\napproved_on: 2026-12-08\n---\n',
  })
  const found = checkKit(root, SETTINGS)
  assert.deepEqual(rulesOf(found), ['UI-K1'])
  assert.match(found[0].message, /ui\/proposals\/tab\.md/)
})

test('a feature is known by its matrix, and a removed one by the screens it held', () => {
  const guard = (files, changed) => rulesOf(guardChange(project(files), SETTINGS, changed).findings)
  const matrix = { 'src/features/orders/api.ts': '', 'ui/features/orders/states.md': '---\npath: composition\n---\n' }
  assert.deepEqual(guard(matrix, ['src/features/orders/api.ts', '.oxlintrc.json']), ['UI-D2'])
  const other = { 'src/features/a/A.tsx': COMPONENT }
  assert.deepEqual(guard(other, ['src/features/hooks/useX.ts', 'src/features/__tests__/a.test.tsx', '.oxlintrc.json']), [])
  assert.deepEqual(guard(other, ['src/features/gone/Gone.tsx', '.oxlintrc.json']), ['UI-C2', 'UI-D2'])
})

test('color names are found in every property that takes a color, and only as colors', () => {
  const found = (css) => lintCss('src/a.css', css, lintContext(SETTINGS)).filter((f) => /"(red|tan|snow)"/i.test(f.message)).length
  for (const css of ['filter: drop-shadow(0 0 0 red)', 'text-decoration: underline red', 'column-rule: thin solid red', 'text-emphasis: dot red', '--accent: red']) {
    assert.equal(found(`.a { ${css} }`), 1, css)
  }
  assert.equal(found('@property --x { syntax: "<color>"; initial-value: red }'), 1)
  for (const css of ['--font-name: Snow, serif', '--grid-area: tan', 'background: theme(colors.red.500)']) assert.equal(found(`.a { ${css} }`), 0, css)
})
