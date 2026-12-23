// Proportionate levels: how deep a level runs on a branch, and which parts a change reaches.
// A reduced run moves the full one to the integration branch; it never removes it.
import { spawnSync } from 'node:child_process'
import { NotRunError } from './outcome.mjs'
import { PLUGIN_KEYS, TAILORING_DIR, globToRegExp, isUnder, setting } from './project.mjs'

export const FULL = 'full'
export const CHANGED = 'changed'
/** The steps of the setup: each one works without the next. */
export const STEPS = { 1: 'tokens and lint', 2: 'Storybook, state matrices and API types', 3: 'visual references and the slow level' }

const matchesAny = (globs, value) => (globs ?? []).some((g) => globToRegExp(g).test(value))

/** The step the project is at; without the setting, the last one. */
export function projectStep(settings) {
  const step = settings.step ?? 3
  if (!(step in STEPS)) throw new NotRunError(`setting "step" must be 1, 2 or 3, not "${step}"`)
  return Number(step)
}

/** Parts of a level the project has installed, and those a later step brings. */
export function partsAtStep(parts, step) {
  const later = parts.filter((p) => (p.step ?? 1) > step)
  return { installed: parts.filter((p) => !later.includes(p)), later }
}

/** Puts the project's folders into the `when` of the parts: `{kit_dir}` stands for the setting of that name. */
export function expandWhen(parts, settings) {
  const folder = (_, key) => String(setting(settings, key)).replace(/^\.\//, '').replace(/\/+$/, '')
  const expand = (glob) => glob.replace(/\{(\w+)\}/g, (whole, key) => (PLUGIN_KEYS.has(key) ? folder(whole, key) : whole))
  return parts.map((p) => (p?.when ? { ...p, when: [p.when].flat().map(expand) } : p))
}

/** The branch under verification and, on a pull request, the branch it goes into. */
export function branchContext(root, env = process.env) {
  let current = env.GITHUB_HEAD_REF || env.GITHUB_REF_NAME || ''
  if (!current) {
    const result = spawnSync('git', ['rev-parse', '--abbrev-ref', 'HEAD'], { cwd: root, encoding: 'utf8' })
    current = result.status === 0 ? result.stdout.trim() : ''
  }
  return { current, target: env.GITHUB_BASE_REF || null }
}

/** Depth of a level: full, or only what the change reaches; with the reason, for the report. */
export function levelDepth(settings, name, { current, target = null, force = null }) {
  if (force) return { depth: force, reason: `--${force} given` }
  const integration = settings.integration_branch
  if (!integration) return { depth: FULL, reason: 'no integration branch in the tailoring' }
  if (current === integration) return { depth: FULL, reason: `on the integration branch ${integration}` }
  const promotion = settings.promotion_branches ?? []
  for (const branch of [target, current]) {
    if (branch && matchesAny(promotion, branch)) return { depth: FULL, reason: `before a promotion to ${branch}` }
  }
  if (!(settings.changed_levels ?? []).includes(name)) return { depth: FULL, reason: `level ${name} always runs in full` }
  return { depth: CHANGED, reason: `on ${current || 'this branch'}: only the parts the change reaches; runs in full on ${integration}` }
}

/**
 * Parts a change reaches. `files` are project paths, or null when the diff cannot be computed. A part without
 * `when` always runs; a part reached by the change pulls in the parts it `needs`. `full` is the reason every part
 * runs, or null.
 */
export function selectParts(parts, files, { unchecked = [], otherWhen = [] } = {}) {
  const everything = (full) => ({ full, selected: new Map(parts.map((p) => [p.part, null])) })
  if (files === null) return everything('the diff against the base cannot be computed: every part runs')
  if (files.some((f) => isUnder(f, TAILORING_DIR))) return everything(`the checks changed (${TAILORING_DIR}/): every part runs`)
  const known = [...unchecked, ...parts.flatMap((p) => p.when ?? []), ...otherWhen.flat()]
  const unknown = files.filter((f) => !matchesAny(known, f))
  if (unknown.length) {
    const shown = unknown.slice(0, 3).join(', ') + (unknown.length > 3 ? ', …' : '')
    return everything(`no part declares ${shown}: every part runs`)
  }
  const reached = new Map()
  for (const p of parts) {
    if (!p.when) reached.set(p.part, files)
    else {
      const matched = files.filter((f) => matchesAny(p.when, f))
      if (matched.length) reached.set(p.part, matched)
    }
  }
  const pending = [...reached.keys()]
  while (pending.length) {
    const name = pending.pop()
    const p = parts.find((x) => x.part === name)
    for (const need of p?.needs ?? []) {
      if (!reached.has(need)) {
        reached.set(need, null)
        pending.push(need)
      }
    }
  }
  return { full: null, selected: new Map(parts.filter((p) => reached.has(p.part)).map((p) => [p.part, reached.get(p.part)])) }
}

/** Quotes a value for the shell. */
export const quote = (value) => `'${String(value).replace(/'/g, `'\\''`)}'`

/** Command of a selected part: its `changed` form on the files it accepts, or its full `run`. */
export function partCommand(part, matched, base, exists) {
  if (!part.changed || matched === null) return part.run
  let command = part.changed.replaceAll('{base}', quote(base))
  if (command.includes('{files}')) {
    const accepted = part.files ? matched.filter((f) => matchesAny(part.files, f)) : matched
    if (accepted.length !== matched.length) return part.run
    const present = accepted.filter((f) => !f.startsWith('/') && exists(f))
    if (present.length === 0) return part.run
    command = command.replaceAll('{files}', present.map(quote).join(' '))
  }
  return command
}
