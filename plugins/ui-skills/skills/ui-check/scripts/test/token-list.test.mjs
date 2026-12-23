import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { test } from 'node:test'
import { project, SETTINGS } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root) => spawnSync(process.execPath, [CLI, 'token-list'], { cwd: root, encoding: 'utf8' })

test('the list holds the semantic tokens, once, and no primitive one', () => {
  const css = ':root {\n  --color-palette-red-700: #a00;\n  --color-feedback-danger-text: var(--color-palette-red-700);\n  --space-scale-2: 8px;\n}\n[data-theme="dark"] { --color-feedback-danger-text: #f88 }\n/* --color-old: 1 */\n'
  const { status, stdout } = run(project({ 'src/tokens/tokens.css': css }))
  assert.equal(status, 0)
  assert.equal(stdout, '--color-feedback-danger-text\n')
})

test('without compiled tokens the list is not run', () => {
  const { status, stderr } = run(project({}, SETTINGS))
  assert.equal(status, 3)
  assert.match(stderr, /src\/tokens/)
})
