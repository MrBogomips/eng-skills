import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { loadSettings } from '../lib/project.mjs'
import { convertTailoring, inspectTailoring } from '../lib/tailoring.mjs'
import { project, rulesOf } from './helpers.mjs'

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const run = (root, args) => spawnSync(process.execPath, [CLI, ...args], { cwd: root, encoding: 'utf8', env: { ...process.env, CI: '' } })

const EARLIER = `# ui-kit tailoring

Choices of this project for the UI kit.

\`\`\`yaml settings
kit_type: own-kit   # the project builds its kit
kit_approver: interface-owner
team_note: kept as it is
\`\`\`

## Notes

Prose for people.
`

test('settings are read from the front matter of every tailoring file', () => {
  const root = project({ '.ui-skills/ui-kit.md': '---\nkit_type: own-kit\n---\n\n# ui-kit tailoring\n' })
  const settings = loadSettings(root)
  assert.equal(settings.kit_type, 'own-kit')
  assert.equal(settings.source_dir, 'src')
})

test('a tailoring file in the earlier form makes the scripts not run, never pass on defaults', () => {
  const root = project({ '.ui-skills/ui-kit.md': EARLIER })
  assert.throws(() => loadSettings(root), /earlier form.*tailoring --convert/)
  const result = run(root, ['coverage'])
  assert.equal(result.status, 3)
})

test('the form check flags a settings block in the body', () => {
  const root = project({ '.ui-skills/ui-kit.md': EARLIER })
  assert.deepEqual(rulesOf(inspectTailoring(root)), ['UI-D7'])
  assert.equal(run(root, ['tailoring']).status, 1)
})

test('the form check flags a front matter that is not a mapping, and keys set by two files', () => {
  const root = project({
    '.ui-skills/ui-kit.md': '---\n- a\n- b\n---\n',
    '.ui-skills/ui-tokens.md': '---\nsource_dir: lib\n---\n',
  })
  const findings = inspectTailoring(root)
  assert.deepEqual(rulesOf(findings), ['UI-D7', 'UI-D7'])
  assert.match(findings.map((f) => f.message).join('\n'), /not a mapping/)
  assert.match(findings.map((f) => f.message).join('\n'), /"source_dir" is also set/)
})

test('keys the plugin does not own are kept and ignored, even when two files set them', () => {
  const root = project({
    '.ui-skills/ui-kit.md': '---\nkit_type: own-kit\nowner: design-team\n---\n',
    '.ui-skills/ui-tokens.md': '---\ntokens_tool: terrazzo\nowner: platform-team\n---\n',
  })
  assert.deepEqual(inspectTailoring(root), [])
  const settings = loadSettings(root)
  assert.equal(settings.owner, undefined)
  assert.equal(settings.tokens_tool, 'terrazzo')
  assert.equal(run(root, ['tailoring']).status, 0)
})

test('the form check passes on front matter files', () => {
  const root = project()
  assert.deepEqual(inspectTailoring(root), [])
  assert.equal(run(root, ['tailoring']).status, 0)
})

test('conversion moves the block into the front matter verbatim and keeps the prose', () => {
  const root = project({ '.ui-skills/ui-kit.md': EARLIER })
  const converted = convertTailoring(root)
  assert.deepEqual(converted, ['.ui-skills/ui-kit.md'])
  const text = readFileSync(path.join(root, '.ui-skills/ui-kit.md'), 'utf8')
  assert.ok(text.startsWith('---\nkit_type: own-kit   # the project builds its kit\nkit_approver: interface-owner\nteam_note: kept as it is\n---\n'))
  assert.match(text, /# ui-kit tailoring\n\nChoices of this project for the UI kit\.\n\n## Notes\n\nProse for people\.\n$/)
  assert.doesNotMatch(text, /```/)
  assert.equal(loadSettings(root).kit_approver, 'interface-owner')
  assert.deepEqual(convertTailoring(root), [])
})

test('conversion refuses a file with both a front matter and a settings block', () => {
  const root = project({ '.ui-skills/ui-kit.md': `---\nkit_type: own-kit\n---\n\n${EARLIER}` })
  assert.throws(() => convertTailoring(root), /both a front matter and a settings block/)
  assert.equal(run(root, ['tailoring', '--convert']).status, 3)
})

test('the convert command reports the files it rewrote', () => {
  const root = project({ '.ui-skills/ui-kit.md': EARLIER })
  const result = run(root, ['tailoring', '--convert'])
  assert.equal(result.status, 0)
  assert.match(result.stdout, /\.ui-skills\/ui-kit\.md converted/)
})
