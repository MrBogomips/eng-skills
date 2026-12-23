// The types of the API: generated from the contract the backend publishes, and equal to the committed ones.
import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { NotRunError } from './outcome.mjs'
import { setting } from './project.mjs'
import { finding } from './report.mjs'
import { quote } from './selection.mjs'

const normalized = (file) => readFileSync(file, 'utf8').replace(/\r\n/g, '\n')

/** Generates the types into a temporary folder, never over the committed file, and compares the two. */
export function apiTypesFindings(root, settings) {
  const contract = setting(settings, 'api_contract')
  const types = setting(settings, 'api_types')
  const command = setting(settings, 'api_types_command')
  if (!existsSync(path.join(root, contract))) throw new NotRunError(`API contract ${contract} not found`)
  if (!command.includes('{out}')) throw new NotRunError('setting "api_types_command" must write to {out}')
  const work = mkdtempSync(path.join(tmpdir(), 'api-types-'))
  try {
    const out = path.join(work, path.basename(types))
    const result = spawnSync(command.replaceAll('{out}', quote(out)), { cwd: root, shell: true, encoding: 'utf8' })
    if (result.status !== 0) throw new NotRunError(`the types generator failed: ${(result.stderr || result.error?.message || '').trim().split('\n')[0]}`)
    if (!existsSync(out)) throw new NotRunError('the types generator wrote nothing to {out}')
    const committed = path.join(root, types)
    if (!existsSync(committed)) return { findings: [finding('UI-C6', types, `types not generated from ${contract}`)], notes: [] }
    if (normalized(out) === normalized(committed)) return { findings: [], notes: [`${types} matches ${contract}`] }
    return { findings: [finding('UI-C6', `${types}:1`, `differs from what ${contract} generates: generate it again, then follow the type errors`)], notes: [] }
  } finally {
    rmSync(work, { recursive: true, force: true })
  }
}
