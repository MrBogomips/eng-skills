// The survey of an existing frontend: counts and places, no judgement, before any tailoring exists.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

const SURVEY = path.join(import.meta.dirname, '..', '..', '..', 'ui-setup', 'scripts', 'survey.mjs')
const FILES = {
  'package.json': JSON.stringify({ dependencies: { react: '19.3.1' }, devDependencies: { typescript: '7.0.2', vite: '8.4.1' } }),
  'src/theme.css': ':root {\n  --green: #2f6b3a;\n  --gap: 8px;\n}\n',
  'src/components/Button.tsx': "import './Button.css'\nexport function Button() {\n  return <button className=\"btn\" />\n}\n",
  'src/components/Button.css': '.btn { background: var(--green); color: #ffffff; padding: 8px; }\n',
  'src/components/Message.tsx': "const HELPER = 1\nexport const Message = ({ text }) => <div style={{ color: '#a63d2f' }}>{text}</div>\n",
  'src/pages/Plots.tsx': "import { Button } from '../components/Button'\nexport default function Plots() {\n  fetch('/api/plots')\n  return <><Button /><button>x</button></>\n}\n",
  'src/pages/Plots.css': '.plots { color: #2F6B3A; }\n',
  'src/pages/legacy.scss': '.a { color: red; }\n',
}
const survey = (files = FILES, args = [], commit = true) => {
  const root = mkdtempSync(path.join(tmpdir(), 'ui-survey-'))
  for (const [rel, text] of Object.entries(files)) {
    mkdirSync(path.dirname(path.join(root, rel)), { recursive: true })
    writeFileSync(path.join(root, rel), text)
  }
  if (commit) {
    const git = (...a) => execFileSync('git', a, { cwd: root, stdio: 'pipe' })
    git('init', '-q')
    git('add', '.')
    git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base')
  }
  return spawnSync(process.execPath, [SURVEY, ...args], { cwd: root, encoding: 'utf8' })
}

test('the report names the stack, the commit and what it read', () => {
  const { status, stdout } = survey()
  assert.equal(status, 0)
  assert.match(stdout, /commit: [0-9a-f]{7,}/)
  assert.match(stdout, /\| framework \| react 19\.3\.1 \|/)
  assert.match(stdout, /\| language \| typescript 7\.0\.2 \|/)
  assert.match(stdout, /\| build \| vite 8\.4\.1 \|/)
  assert.match(stdout, /not read: 1 `\.scss`/)
})

test('components are listed with their place and the files that import them', () => {
  const { stdout } = survey()
  assert.match(stdout, /\| Button \| `src\/components\/Button\.tsx:2` \| 1 \|/)
  assert.match(stdout, /\| Message \| `src\/components\/Message\.tsx:2` \| 0 \|/)
  assert.match(stdout, /\| Plots \| `src\/pages\/Plots\.tsx:2` \| 0 \|/)
  assert.doesNotMatch(stdout, /HELPER/)
})

test('native controls are counted where they are written', () => {
  assert.match(survey().stdout, /\| `<button>` \| 2 \| `src\/components\/Button\.tsx:3`, `src\/pages\/Plots\.tsx:4` \|/)
})

test('raw values are grouped by value, whatever its case, and those that declare a variable are kept apart', () => {
  const { stdout } = survey()
  assert.match(stdout, /\| `#2f6b3a` \| 1 \| `src\/pages\/Plots\.css:1` \|/)
  assert.match(stdout, /\| `#a63d2f` \| 1 \| `src\/components\/Message\.tsx:2` \|/)
  assert.match(stdout, /\| `--green` \| `#2f6b3a` \| `src\/theme\.css:2` \| 1 \|/)
  assert.match(stdout, /\| `--gap` \| `8px` \| `src\/theme\.css:3` \| 0 \|/)
})

test('token adoption and calls to the API are counted by file', () => {
  const { stdout } = survey()
  assert.match(stdout, /\| `src\/components\/Button\.css` \| 1 \| 2 \|/)
  assert.match(stdout, /`src\/pages\/Plots\.tsx:3`/)
})

test('a survey states no severity, rule or verdict', () => {
  assert.doesNotMatch(survey().stdout, /\bUI-[A-Z]\d|severity|verdict|should|\bhigh\b/i)
})

test('outside git the commit is unknown; a missing source folder is not run', () => {
  assert.match(survey(FILES, [], false).stdout, /commit: unknown/)
  assert.equal(survey(FILES, ['--source', 'app']).status, 3)
})
