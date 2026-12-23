// The Storybook the project has installed, its official skills and its accessibility setting.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { loadSettings } from '../lib/project.mjs'
import { checkToolchain } from '../lib/toolchain.mjs'
import { project, rulesOf, SETTINGS } from './helpers.mjs'

const PREVIEW = "export default definePreview({ parameters: { a11y: { test: 'error' } } })\n"
const check = (files, major = 11) => {
  const root = project(files, { ...SETTINGS, storybook_major: major })
  return checkToolchain(root, loadSettings(root)).findings
}

test('accessibility as an error in the preview passes', () => {
  assert.deepEqual(check({ '.storybook/preview.tsx': PREVIEW }), [])
})

test('a preview that does not make accessibility an error fails, and so does no preview', () => {
  assert.deepEqual(rulesOf(check({ '.storybook/preview.tsx': PREVIEW.replace("'error'", "'todo'") })), ['UI-A1'])
  assert.deepEqual(rulesOf(check({ '.storybook/preview.tsx': "// a11y: { test: 'error' }\nexport default {}\n" })), ['UI-A1'])
  assert.deepEqual(rulesOf(check({})), ['UI-A1'])
})

test('a Storybook outside the supported version fails', () => {
  assert.deepEqual(rulesOf(check({ '.storybook/preview.tsx': PREVIEW }, 9)), ['UI-D6'])
})
