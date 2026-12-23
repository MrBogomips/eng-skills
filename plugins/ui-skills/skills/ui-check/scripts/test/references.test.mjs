// The code references of the patterns: they name a file that exists and a commit that is in the base's history.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { appendFileSync, symlinkSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { NotRunError } from '../lib/outcome.mjs'
import { checkReferences } from '../lib/references.mjs'
import { project, SETTINGS } from './helpers.mjs'

const S = { ...SETTINGS, patterns_dir: 'ui/patterns', feature_patterns_dir: 'ui/feature-patterns' }
const card = (fields) => `---\n${Object.entries({ pattern: 'text-field', reference: 'src/kit/TextField.tsx:2', ...fields }).map(([k, v]) => `${k}: ${v}`).join('\n')}\n---\n`

function repository(files = {}) {
  const root = project({ 'src/kit/TextField.tsx': 'line 1\nline 2\n', ...files })
  const git = (...args) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@example.com', ...args], { cwd: root, encoding: 'utf8' }).trim()
  git('init', '-q', '-b', 'main')
  git('add', 'src')
  git('commit', '-qm', 'first')
  return { root, git, first: git('rev-parse', '--short', 'HEAD') }
}
const write = (root, rel, text) => writeFileSync(path.join(root, rel), text)
const found = (root, base = 'main') => {
  const { findings, notes } = checkReferences(root, S, base)
  return { findings: findings.map((f) => `${f.rule} ${f.where} ${f.message}`), notes: notes.join('\n') }
}

test('no reference is a pass that says so, with or without folders', () => {
  const { root } = repository()
  assert.deepEqual(found(root).findings, [])
  assert.match(found(root).notes, /no pattern reference/)
  assert.deepEqual(checkReferences(project(), SETTINGS, 'main').findings, [])
})

test('a reference that holds passes, and a file changed since is a recommendation', () => {
  const { root, git, first } = repository({ 'ui/patterns/text-field.md': '' })
  write(root, 'ui/patterns/text-field.md', card({ commit: first }))
  assert.deepEqual(found(root).findings, [])
  assert.doesNotMatch(found(root).notes, /changed/)
  appendFileSync(path.join(root, 'src/kit/TextField.tsx'), 'line 3\n')
  git('commit', '-qam', 'second')
  assert.deepEqual(found(root).findings, [])
  assert.match(found(root).notes, /src\/kit\/TextField\.tsx changed since/)
})

test('missing files, lines, commits and fields are found, in both folders', () => {
  const { root, first } = repository({ 'ui/patterns/README.md': '# Index', 'ui/patterns/a.md': '', 'ui/feature-patterns/b.md': '' })
  const cases = [
    [{ pattern: 'a', commit: first, reference: 'src/kit/Gone.tsx:1' }, /not found/],
    [{ pattern: 'a', commit: first, reference: 'src/kit/TextField.tsx:40' }, /line 40/],
    [{ pattern: 'a', commit: first, reference: '../outside.ts' }, /inside the project/],
    [{ pattern: 'a', commit: '0000000' }, /0000000/],
    [{ pattern: 'a', commit: '12345e7' }, /12345e7/],
    [{ pattern: 'a', commit: '""' }, /"commit"/],
    [{ pattern: 'other', commit: first }, /file name/],
  ]
  write(root, 'ui/feature-patterns/b.md', card({ pattern: 'b', commit: first }))
  for (const [fields, message] of cases) {
    write(root, 'ui/patterns/a.md', card(fields))
    const { findings } = found(root)
    assert.equal(findings.length, 1, JSON.stringify([fields, findings]))
    assert.match(findings[0], /^UI-D12 ui\/patterns\/a\.md:1 /)
    assert.match(findings[0], message)
  }
  write(root, 'ui/patterns/a.md', card({ pattern: 'a', commit: first }))
  write(root, 'ui/feature-patterns/b.md', card({ pattern: 'b', commit: '1234567' }))
  assert.match(found(root).findings.join(), /ui\/feature-patterns\/b\.md/)
})

test('a commit of the branch only is no reference: a squash merge drops it', () => {
  const { root, git } = repository({ 'ui/patterns/text-field.md': '' })
  git('switch', '-qc', 'feature/x')
  appendFileSync(path.join(root, 'src/kit/TextField.tsx'), 'line 3\n')
  git('commit', '-qam', 'on the branch')
  write(root, 'ui/patterns/text-field.md', card({ commit: git('rev-parse', '--short', 'HEAD') }))
  assert.match(found(root).findings.join(), /not in the history of main/)
})

test('without the history the check does not run', () => {
  const reference = { 'ui/patterns/text-field.md': card({ commit: 'abcdef1' }) }
  assert.throws(() => found(project({ 'src/kit/TextField.tsx': 'line 1\nline 2\n', ...reference })), NotRunError)
  const { root } = repository(reference)
  assert.throws(() => found(root, 'origin/main'), NotRunError)
  const cut = repository({ 'ui/patterns/text-field.md': '' })
  write(cut.root, 'ui/patterns/text-field.md', card({ commit: cut.first }))
  appendFileSync(path.join(cut.root, 'src/kit/TextField.tsx'), 'line 3\n')
  cut.git('add', '-A', 'src', 'ui', '.ui-skills', 'package.json')
  cut.git('commit', '-qm', 'second')
  const copy = path.join(project(), 'copy')
  execFileSync('git', ['clone', '-q', '--depth', '1', `file://${cut.root}`, copy])
  symlinkSync(path.join(process.cwd(), 'node_modules'), path.join(copy, 'node_modules'), 'dir')
  assert.throws(() => found(copy, 'HEAD'), (error) => error instanceof NotRunError && /history is cut/.test(error.message))
})
