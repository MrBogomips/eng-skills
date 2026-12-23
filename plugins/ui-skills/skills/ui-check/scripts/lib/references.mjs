// The code references of the patterns a project adopted: one file per pattern, naming where the code is and since when.
import { existsSync, readFileSync, statSync } from 'node:fs'
import path from 'node:path'
import { changedSince, commitState } from './git.mjs'
import { NotRunError } from './outcome.mjs'
import { listFiles, readFrontMatter } from './project.mjs'
import { finding } from './report.mjs'

const COMMIT = /^[0-9a-f]{7,40}$/i

/** The front matter with the commit as it is written: YAML reads 0012345 and 12345e7 as numbers. */
function referenceOf(root, rel) {
  const { header } = readFrontMatter(root, rel)
  if (!header) return null
  const written = readFileSync(path.join(root, rel), 'utf8').match(/^commit:[ \t]*["']?([^\s"'#]+)/m)
  return { ...header, commit: written?.[1] ?? null }
}

/** The problem of a reference that no history is needed for, or null. */
function problemOf(root, rel, header) {
  for (const key of ['pattern', 'reference', 'commit']) if (!header?.[key]) return `reference without "${key}"`
  if (header.pattern !== path.posix.basename(rel, '.md')) return `pattern "${header.pattern}" is not the file name`
  const [, file, line] = String(header.reference).match(/^(.*?)(?::(\d+))?$/)
  if (path.isAbsolute(file) || path.posix.normalize(file).startsWith('..')) return `${file} is not a path inside the project`
  const absolute = path.join(root, file)
  if (!existsSync(absolute) || !statSync(absolute).isFile()) return `${file} not found`
  const lines = readFileSync(absolute, 'utf8').replace(/\n$/, '').split('\n').length
  return line && Number(line) > lines ? `${file} has no line ${line}: it has ${lines}` : null
}

/** A reference that no longer holds is a finding; a file changed since the commit is a note: a person looks again. */
export function checkReferences(root, settings, base) {
  const folders = [...new Set([settings.patterns_dir, settings.feature_patterns_dir].filter(Boolean))]
  const files = folders.flatMap((dir) => listFiles(root, dir)).filter((f) => f.endsWith('.md') && !f.endsWith('README.md'))
  if (files.length === 0) return { findings: [], notes: ['no pattern reference recorded'] }
  const findings = []
  const notes = []
  for (const rel of files) {
    const header = referenceOf(root, rel)
    if (!header) {
      notes.push(`${rel} has no front matter: not read as a reference`)
      continue
    }
    const report = (message) => findings.push(finding('UI-D12', `${rel}:1`, message))
    const problem = problemOf(root, rel, header)
    if (problem) {
      report(problem)
      continue
    }
    const { commit } = header
    const state = COMMIT.test(commit) ? commitState(root, commit, base) : 'outside'
    if (state === 'unknown') throw new NotRunError(`commit ${commit} of ${rel} is not here and the history is cut: fetch it in full`)
    const file = String(header.reference).replace(/:\d+$/, '')
    if (state === 'outside') report(`commit ${commit} is not in the history of ${base}`)
    else if (changedSince(root, commit, file)) notes.push(`recommendation: ${file} changed since ${commit}: see that it still shows the pattern, then update ${rel}`)
  }
  return { findings, notes: [`${files.length} pattern references`, ...notes] }
}
