import assert from 'node:assert/strict'
import { test } from 'node:test'
import { checkFeatures, checkKit, storyExports } from '../lib/coverage.mjs'
import { loadSettings } from '../lib/project.mjs'
import { project, rulesOf } from './helpers.mjs'

const STORIES = `import preview from '../../../.storybook/preview'
const meta = preview.meta({ component: Button })
export const Primary = meta.story({
  play: async ({ canvas }) => { await expect(canvas.getByRole('button')).toBeEnabled() },
})
export const Secondary = meta.story({ args: { variant: 'secondary' } })
export const Keyboard = meta.story({
  play: async ({ canvas, userEvent }) => { await userEvent.tab(); await expect(canvas.getByRole('button')).toHaveFocus() },
})
`
const CONTRACT = (variants, keyboard = 'Button.stories.tsx#Keyboard') => `---
component: button
source: src/kit/Button
variants:
${variants.map((v) => `  - {id: ${v.toLowerCase()}, story: Button.stories.tsx#${v}}`).join('\n')}
states: []
keyboard:
  - {id: tab-focus, story: ${keyboard}}
---
## Props
## Events
## Keyboard and focus
`
const PROPOSAL = '---\ncomponent: button\nclosest: none\napproved_by: interface-owner\napproved_on: 2026-12-08\n---\n'

const kit = (files) => {
  const root = project({
    'src/kit/Button/Button.tsx': 'export {}',
    'src/kit/Button/Button.stories.tsx': STORIES,
    'ui/proposals/button.md': PROPOSAL,
    ...files,
  })
  return checkKit(root, loadSettings(root))
}

test('story exports are split by their definitions', () => {
  assert.deepEqual([...storyExports(STORIES).keys()], ['Primary', 'Secondary', 'Keyboard'])
})

test('a covered contract passes', () => {
  assert.deepEqual(kit({ 'ui/contracts/button.md': CONTRACT(['Primary']) }), [])
})

test('a kit component without a contract fails', () => {
  assert.deepEqual(rulesOf(kit({})), ['UI-K2'])
})

test('a variant whose story runs no assertion fails', () => {
  const findings = kit({ 'ui/contracts/button.md': CONTRACT(['Primary', 'Secondary', 'Missing']) })
  assert.deepEqual(rulesOf(findings), ['UI-K3', 'UI-K3'])
  assert.match(findings[0].message, /runs no assertion/)
  assert.match(findings[1].message, /not found/)
})

test('a keyboard requirement needs a story that drives the keyboard', () => {
  const findings = kit({ 'ui/contracts/button.md': CONTRACT(['Primary'], 'Button.stories.tsx#Primary') })
  assert.deepEqual(rulesOf(findings), ['UI-K4'])
})

test('a contract without its sections or an approved proposal fails', () => {
  const root = project({
    'src/kit/Button/Button.stories.tsx': STORIES,
    'ui/contracts/button.md': '---\ncomponent: button\nsource: src/kit/Button\nvariants: []\nstates: []\nkeyboard: []\n---\n## Props\n',
    'ui/proposals/button.md': '---\ncomponent: button\nclosest: none\n---\n',
  })
  assert.deepEqual(rulesOf(checkKit(root, loadSettings(root))), ['UI-K1', 'UI-K1', 'UI-K2', 'UI-K2'])
})

const MATRIX = (extra = '') => `---
feature: orders
path: composition
approved_by: frontend-owner
approved_on: 2026-12-08
states:
  - {id: empty, story: Orders.stories.tsx#Primary}
${extra}---
`

const features = (files) => {
  const root = project({ 'src/features/orders/Orders.stories.tsx': STORIES, ...files })
  return checkFeatures(root, loadSettings(root))
}

test('a feature with an approved matrix covered by stories passes', () => {
  assert.deepEqual(features({ 'ui/features/orders/states.md': MATRIX() }), [])
})

test('a feature without a matrix fails', () => {
  assert.deepEqual(rulesOf(features({})), ['UI-C2'])
})

test('a matrix row without a story with assertions fails', () => {
  const findings = features({ 'ui/features/orders/states.md': MATRIX('  - {id: error, story: Orders.stories.tsx#Secondary}\n') })
  assert.deepEqual(rulesOf(findings), ['UI-C3'])
})

test('an unapproved matrix fails', () => {
  const findings = features({ 'ui/features/orders/states.md': MATRIX().replace('approved_by: frontend-owner', 'approved_by:') })
  assert.deepEqual(rulesOf(findings), ['UI-C2'])
})
