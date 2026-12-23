// The Storybook the project has installed, its official skills and its accessibility setting.
import assert from 'node:assert/strict'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { loadSettings } from '../lib/project.mjs'
import { checkToolchain, isProved } from '../lib/toolchain.mjs'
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

test('a version of the supported major outside the proved range is a warning, not a failure', () => {
  for (const [version, warned] of [['11.0.1', true], ['11.0.2', false], ['11.0.9', false], ['11.1.0', false], ['11.1.1', true], ['11.2.0-beta.1', true]]) {
    assert.equal(!isProved(version), warned, version)
    const root = project({ '.storybook/preview.tsx': PREVIEW }, { ...SETTINGS, storybook_major: 11 })
    rmSync(path.join(root, 'node_modules'))
    mkdirSync(path.join(root, 'node_modules/storybook'), { recursive: true })
    writeFileSync(path.join(root, 'node_modules/storybook/package.json'), JSON.stringify({ name: 'storybook', version }))
    const { findings, notes } = checkToolchain(root, { storybook_major: 11 })
    assert.deepEqual(findings, [], version)
    assert.equal(/warning: .*not guaranteed/.test(notes.join()), warned, version)
  }
})
