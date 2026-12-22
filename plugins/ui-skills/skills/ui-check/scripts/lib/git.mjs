// The change under check: the files a branch changes against its base.
import { spawnSync } from 'node:child_process'
import { NotRunError } from './outcome.mjs'

function git(root, args) {
  const result = spawnSync('git', args, { cwd: root, encoding: 'utf8' })
  if (result.error) throw new NotRunError(`git is not available: ${result.error.message}`)
  return result
}

/** Path of the project root relative to the repository root ('' when they coincide). */
export function projectPrefix(root) {
  const result = git(root, ['rev-parse', '--show-prefix'])
  if (result.status !== 0) throw new NotRunError(`not a git repository: ${root}`)
  return result.stdout.trim().replace(/\/+$/, '')
}

/**
 * Files changed between the merge base of `base` and the working tree, committed or not, plus untracked files.
 * Paths are relative to the repository root. An unknown base means the check cannot run.
 */
export function changedFiles(root, base) {
  const mergeBase = git(root, ['merge-base', base, 'HEAD'])
  if (mergeBase.status !== 0) {
    throw new NotRunError(`base "${base}" cannot be resolved: fetch it, or pass --base <ref>`)
  }
  const top = git(root, ['rev-parse', '--show-toplevel']).stdout.trim()
  const diff = git(top, ['diff', '--name-only', '--no-renames', mergeBase.stdout.trim()])
  const untracked = git(top, ['ls-files', '--others', '--exclude-standard'])
  if (diff.status !== 0 || untracked.status !== 0) throw new NotRunError(`git diff failed: ${diff.stderr}`)
  const files = `${diff.stdout}\n${untracked.stdout}`.split('\n').map((l) => l.trim()).filter(Boolean)
  return [...new Set(files)].sort()
}
