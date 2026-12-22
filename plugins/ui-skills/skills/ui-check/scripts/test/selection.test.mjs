import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { levelDepth, partCommand, selectParts } from '../lib/selection.mjs'
import { project, SETTINGS } from './helpers.mjs'

const DEPTH = { integration_branch: 'main', promotion_branches: ['release/*'], changed_levels: ['slow'] }

test('a level runs in full on the integration branch and before a promotion', () => {
  assert.equal(levelDepth(DEPTH, 'slow', { current: 'main' }).depth, 'full')
  assert.equal(levelDepth(DEPTH, 'slow', { current: 'main', target: 'release/1.2' }).depth, 'full')
  assert.equal(levelDepth(DEPTH, 'slow', { current: 'feature/x', target: 'release/1.2' }).depth, 'full')
})

test('on other branches only the levels declared as changed run what the change reaches', () => {
  assert.equal(levelDepth(DEPTH, 'slow', { current: 'feature/x', target: 'main' }).depth, 'changed')
  assert.equal(levelDepth(DEPTH, 'fast', { current: 'feature/x', target: 'main' }).depth, 'full')
})

test('flags force the depth', () => {
  assert.equal(levelDepth(DEPTH, 'fast', { current: 'feature/x', force: 'changed' }).depth, 'changed')
  assert.equal(levelDepth(DEPTH, 'slow', { current: 'feature/x', force: 'full' }).depth, 'full')
})

test('without branch settings every level runs in full', () => {
  assert.equal(levelDepth({}, 'slow', { current: 'feature/x', target: 'main' }).depth, 'full')
})

const PARTS = [
  { part: 'build', run: 'build', when: ['src/**'] },
  { part: 'visual', run: 'visual', when: ['src/kit/**', 'ui/visual/**'], needs: ['build'] },
  { part: 'e2e', run: 'e2e', when: ['tests/e2e/**'], needs: ['build'] },
  { part: 'summary', run: 'summary' },
]
const KNOWN = { unchecked: ['docs/**', '/*.md'], otherWhen: [['ui/contracts/**']] }

test('parts run when the change reaches them, with the parts they need', () => {
  const { full, selected } = selectParts(PARTS, ['tests/e2e/flow.spec.ts'], KNOWN)
  assert.equal(full, null)
  assert.deepEqual([...selected.keys()], ['build', 'e2e', 'summary'])
  assert.deepEqual(selected.get('e2e'), ['tests/e2e/flow.spec.ts'])
})

test('a change no part needs skips every part that declares when it runs', () => {
  const { full, selected } = selectParts(PARTS, ['docs/guide.md', '/README.md', 'ui/contracts/button.md'], KNOWN)
  assert.equal(full, null)
  assert.deepEqual([...selected.keys()], ['summary'])
})

test('an unknown path, a change to the checks or no diff runs every part', () => {
  assert.match(selectParts(PARTS, ['public/logo.svg'], KNOWN).full, /no part declares public\/logo\.svg/)
  assert.match(selectParts(PARTS, ['.ui-skills/ui-check.md'], KNOWN).full, /checks changed/)
  assert.match(selectParts(PARTS, null, KNOWN).full, /diff/)
})

test('the changed command gets only the files it accepts, and the full command otherwise', () => {
  const lint = { part: 'lint', run: 'oxlint', changed: 'oxlint {files}', files: ['**/*.ts', '**/*.tsx'] }
  assert.equal(partCommand(lint, ['src/a.ts', "src/it's.tsx"], 'origin/main', () => true), `oxlint 'src/a.ts' 'src/it'\\''s.tsx'`)
  assert.equal(partCommand(lint, ['src/a.ts', '.oxlintrc.json'], 'origin/main', () => true), 'oxlint')
  assert.equal(partCommand(lint, ['src/gone.ts'], 'origin/main', () => false), 'oxlint')
  const stories = { part: 'stories', run: 'vitest run', changed: 'vitest run --changed {base}' }
  assert.equal(partCommand(stories, ['src/a.tsx'], 'origin/main', () => true), `vitest run --changed 'origin/main'`)
  assert.equal(partCommand({ part: 'x', run: 'x' }, ['src/a.ts'], 'b', () => true), 'x')
})

const CLI = path.join(import.meta.dirname, '..', 'ui-check.mjs')
const git = (root, ...args) => spawnSync('git', args, { cwd: root, encoding: 'utf8' })
const run = (root, args, env = {}) =>
  spawnSync(process.execPath, [CLI, ...args], {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, CI: 'true', GITHUB_HEAD_REF: '', GITHUB_BASE_REF: '', GITHUB_REF_NAME: '', HARNESS_TRACE_DIR: '', GITHUB_STEP_SUMMARY: '', ...env },
  })

function repository(parts) {
  const root = project({}, { ...SETTINGS, ...DEPTH, base_ref: 'main', unchecked_paths: ['docs/**'], levels: { slow: parts } })
  git(root, 'init', '-q', '-b', 'main')
  git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'base')
  git(root, 'add', '-A')
  git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'project')
  git(root, 'switch', '-q', '-c', 'feature/x')
  return root
}

test('a level on a pull request skips the parts the change does not reach, and says so', () => {
  const failing = [{ part: 'e2e', run: 'node -e "process.exit(1)"', when: ['tests/e2e/**'] }]
  const pr = { GITHUB_HEAD_REF: 'feature/x', GITHUB_BASE_REF: 'main' }

  const unknown = repository(failing)
  writeFileSync(path.join(unknown, 'README.md'), '')
  assert.equal(run(unknown, ['level', 'slow'], pr).status, 1, 'an unknown path runs every part')

  const docs = repository(failing)
  mkdirSync(path.join(docs, 'docs'))
  writeFileSync(path.join(docs, 'docs/guide.md'), '')
  const skipped = run(docs, ['level', 'slow'], pr)
  assert.equal(skipped.status, 0)
  assert.match(skipped.stdout, /\| e2e \| skipped \|/)
  assert.match(skipped.stdout, /runs in full on main/)
  assert.equal(run(docs, ['level', 'slow'], { GITHUB_REF_NAME: 'main' }).status, 1, 'the integration branch runs every part')
  assert.equal(run(docs, ['level', 'slow', '--full'], pr).status, 1, 'a forced full run runs every part')
})
