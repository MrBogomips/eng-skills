// The script that proposes visual references: they travel alone, on a branch based on the target branch.
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { copyFileSync, cpSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { project } from './helpers.mjs'

const SCRIPT = path.join(import.meta.dirname, '..', 'visual-references.sh')
// Stands for the real command: writes the images the change renders and removes those of stories that are gone.
const RENDER = "require('fs').writeFileSync('ui/visual/button.png', 'new'); require('fs').writeFileSync('ui/visual/alert.png', 'same'); require('fs').rmSync('ui/visual/old.png', { force: true })\n"

const setup = (images) => {
  const root = project({ 'app/ui/visual/alert.png': 'same', 'app/package.json': '{"type": "commonjs"}', 'app/src/a.ts': 'main', ...images })
  const git = (...args) => execFileSync('git', args, { cwd: root, stdio: 'pipe', encoding: 'utf8' })
  const as = ['-c', 'user.name=t', '-c', 'user.email=t@t']
  const remote = `${root}-remote.git`
  execFileSync('git', ['init', '-q', '--bare', '-b', 'main', remote])
  git('init', '-q', '-b', 'main')
  git('add', 'app')
  git(...as, 'commit', '-qm', 'base')
  git('remote', 'add', 'origin', remote)
  git('push', '-q', 'origin', 'main')
  git('checkout', '-qb', 'feature/x')
  const app = path.join(root, 'app')
  writeFileSync(path.join(app, 'src/a.ts'), 'changed')
  git(...as, 'commit', '-qam', 'change')
  mkdirSync(path.join(app, '.ui-skills/scripts'), { recursive: true })
  copyFileSync(SCRIPT, path.join(app, '.ui-skills/scripts/visual-references.sh'))
  writeFileSync(path.join(app, '.ui-skills/scripts/ui-check.mjs'), `import { createRequire } from 'node:module'\nconst require = createRequire(import.meta.url)\n${RENDER}`)
  cpSync(path.join(path.dirname(SCRIPT), 'lib'), path.join(app, '.ui-skills/scripts/lib'), { recursive: true })
  writeFileSync(path.join(app, '.ui-skills/ui-check.md'), '---\nvisual_dir: ui/visual\n---\n')
  const output = path.join(root, 'output')
  writeFileSync(output, '')
  const env = { ...process.env, SOURCE: 'feature/x', BASE: 'main', GITHUB_OUTPUT: output, GITHUB_REPOSITORY: '', GITHUB_STEP_SUMMARY: '' }
  const result = spawnSync('bash', ['.ui-skills/scripts/visual-references.sh'], { cwd: app, encoding: 'utf8', env })
  return { result, git, output: readFileSync(output, 'utf8') }
}

test('the new images go to a branch of their own, without the change that needs them', () => {
  const { result, git, output } = setup({ 'app/ui/visual/old.png': 'orphan' })
  assert.equal(result.status, 0, result.stderr)
  assert.equal(output, 'branch=visual-references/feature/x\n')
  git('fetch', '-q', 'origin')
  const changed = git('diff', '--name-status', 'origin/main', 'origin/visual-references/feature/x').trim().split('\n')
  assert.deepEqual(changed, ['A\tapp/ui/visual/button.png', 'D\tapp/ui/visual/old.png'])
})

test('references that already match push nothing and name no branch', () => {
  const { result, output } = setup({ 'app/ui/visual/button.png': 'new' })
  assert.equal(result.status, 0, result.stderr)
  assert.match(result.stdout, /nothing to push/)
  assert.equal(output, '')
})
