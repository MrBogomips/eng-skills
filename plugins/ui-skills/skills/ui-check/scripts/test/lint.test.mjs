import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lintContext, lintProject } from '../lib/lint.mjs'
import { applyBaseline, countViolations } from '../lib/ratchet.mjs'
import { loadSettings } from '../lib/project.mjs'
import { project, rulesOf } from './helpers.mjs'

const lint = (files) => {
  const root = project(files)
  return lintProject(root, lintContext(loadSettings(root)))
}

test('a file with four kinds of violation gets four findings', () => {
  const findings = lint({
    'src/features/orders/Orders.css': [
      '.orders { color: #ff0000; }', // raw value
      '.orders { padding: var(--space-scale-2); }', // primitive token
      '.orders .kit-button { margin: var(--space-page); }', // kit override
    ].join('\n'),
    'src/features/orders/Orders.tsx': "import { client } from '../../data/client'\n", // view imports data
  })
  assert.deepEqual(rulesOf(findings), ['UI-C4', 'UI-K6', 'UI-T3', 'UI-T4'])
  assert.equal(findings.find((f) => f.rule === 'UI-K6').where, 'src/features/orders/Orders.css:3')
})

test('semantic tokens, comments and unitless numbers are not violations', () => {
  const findings = lint({
    'src/kit/Button/Button.css': '/* #fff 4px */\n.kit-button { padding: var(--space-control-medium-block); font-weight: 600; flex: 1 0 0; width: 100%; }',
  })
  assert.deepEqual(findings, [])
})

test('raw values in color functions and lengths are found', () => {
  const findings = lint({ 'src/App.css': '.a { color: oklch(70% 0.1 250); margin: 0.5rem 2px; }' })
  assert.deepEqual(rulesOf(findings), ['UI-T3', 'UI-T3', 'UI-T3'])
})

test('generated token files are not linted', () => {
  assert.deepEqual(lint({ 'src/tokens/tokens.css': ':root { --color-palette-white: #fff; }' }), [])
})

test('import boundaries: kit, views, containers, stories and prototype', () => {
  const findings = lint({
    'src/kit/Button/Button.tsx': "import '../../features/orders/Orders'\nimport '../../tokens/tokens.css'\nimport { useState } from 'react'\n",
    'src/kit/Button/Button.stories.tsx': "import preview from '../../../.storybook/preview'\n",
    'src/features/orders/Orders.container.tsx': "import { client } from '../../data/client'\n",
    'src/features/orders/Orders.stories.tsx': "import { FakeClient } from '../../data/fake'\n",
    'src/App.tsx': "import { Sketch } from './prototype/Sketch'\n",
    'src/prototype/Sketch.tsx': "import { Button } from '../kit/Button/Button'\n",
  })
  assert.deepEqual(
    findings.map((f) => `${f.rule} ${f.where}`).sort(),
    ['UI-C5 src/App.tsx:1', 'UI-C5 src/prototype/Sketch.tsx:1', 'UI-K5 src/kit/Button/Button.tsx:1'],
  )
})

test('inline styles outside stories are raw values', () => {
  const findings = lint({
    'src/features/orders/Orders.tsx': 'export const A = () => <div style={{ color: "red" }} />\n',
    'src/features/orders/Orders.stories.tsx': 'export const B = () => <div style={{ width: 300 }} />\n',
  })
  assert.deepEqual(findings.map((f) => f.where), ['src/features/orders/Orders.tsx:1'])
})

test('inline disables, skipped tests, thresholds and accessibility opt-outs are counted', () => {
  const findings = lint({
    'src/features/orders/Orders.tsx': '// oxlint-disable-next-line\n// @ts-expect-error\nexport {}\n',
    'src/features/orders/Orders.stories.tsx': "export const A = meta.story({ parameters: { a11y: { test: 'off' } } })\n",
    'tests/e2e/orders.spec.ts': "test.skip('x', () => {})\nexpect(page).toHaveScreenshot({ maxDiffPixels: 10 })\n",
  })
  assert.deepEqual(rulesOf(findings), ['UI-A1', 'UI-D3', 'UI-D3', 'UI-D3', 'UI-D3'])
})

test('the baseline freezes existing violations and catches new ones', () => {
  const v = (where, rule = 'UI-T3') => ({ rule, where, message: '', severity: 'medium' })
  const frozen = countViolations([v('a.css:1'), v('a.css:4')])
  assert.deepEqual(applyBaseline([v('a.css:2'), v('a.css:5')], frozen), { grown: [], shrunk: [] })
  const { grown } = applyBaseline([v('a.css:1'), v('a.css:2'), v('a.css:3')], frozen)
  assert.equal(grown.length, 3)
  const { shrunk } = applyBaseline([v('a.css:1')], frozen)
  assert.deepEqual(shrunk, ['a.css UI-T3: 2 frozen, 1 left'])
  assert.equal(applyBaseline([v('b.css:1', 'UI-D3')], frozen).grown.length, 1)
})
