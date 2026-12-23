// Access to the target project: its dependencies, its tailoring settings and its files.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'
import { NotRunError } from './outcome.mjs'

export const TAILORING_DIR = '.ui-skills'
/** YAML front matter at the top of a Markdown file. */
export const FRONT_MATTER = /^---\r?\n(?:([\s\S]*?)\r?\n)?---[ \t]*(?:\r?\n|$)/
/** Settings block in the body: the earlier form of a tailoring file. */
export const SETTINGS_FENCE = /^```ya?ml settings[ \t]*\n([\s\S]*?)^```/m
/**
 * Keys of the plugin's own in the tailoring files. Any other key belongs to whoever added it: the scripts keep it in
 * the file and do not read it. The plugin's tests keep this list equal to the keys of the tailoring templates.
 */
export const PLUGIN_KEYS = new Set([
  'stack', 'api_contract', 'api_types', 'api_types_command', 'api_error_schema', 'api_errors_without_state', 'api_simulation', 'decisions_dir', 'open_choices',
  'tokens_tool', 'tokens_resolver', 'tokens_out', 'primitive_token_prefixes',
  'kit_type', 'kit_packages', 'kit_elements', 'kit_dir', 'kit_class_prefix', 'contracts_dir', 'proposals_dir', 'patterns_dir', 'kit_approver',
  'features_dir', 'matrices_dir', 'data_dir', 'container_suffix', 'prototype_dir', 'feature_patterns_dir', 'feature_approver',
  'step', 'storybook_major', 'source_dir', 'scan_dirs', 'import_aliases', 'violations_baseline', 'visual_dir', 'storybook_static_dir',
  'key_page_tag', 'visual_command', 'base_ref', 'protected_in_feature_changes', 'ci_only_levels',
  'level_budget_seconds', 'integration_branch', 'promotion_branches', 'changed_levels', 'unchecked_paths', 'levels',
])
const SKIPPED_DIRS = new Set(['node_modules', '.git', 'dist', 'storybook-static', 'test-results'])

/** Loads a package from the project's own dependencies, not from the plugin. */
export function projectRequire(root, name) {
  for (const base of new Set([root, process.cwd()])) {
    try {
      return createRequire(path.join(base, 'package.json'))(name)
    } catch {
      // try the next base
    }
  }
  throw new NotRunError(`package "${name}" is not installed in the project: add it to its devDependencies`)
}

export function parseYaml(root, text, where) {
  const { parse } = projectRequire(root, 'yaml')
  try {
    return parse(text) ?? {}
  } catch (error) {
    throw new NotRunError(`${where}: invalid YAML: ${error.message}`)
  }
}

/** Names of the tailoring files of the project, sorted. */
export function tailoringFiles(root) {
  const dir = path.join(root, TAILORING_DIR)
  if (!existsSync(dir)) throw new NotRunError(`no tailoring folder ${TAILORING_DIR}/ in ${root}`)
  return readdirSync(dir).filter((n) => n.endsWith('.md')).sort()
}

/** Reads the front matter of every tailoring file and merges the plugin's keys, which are unique across files. */
export function loadSettings(root) {
  const settings = {}
  for (const name of tailoringFiles(root)) {
    const rel = `${TAILORING_DIR}/${name}`
    const text = readFileSync(path.join(root, rel), 'utf8')
    if (SETTINGS_FENCE.test(text)) {
      throw new NotRunError(`${rel} is in an earlier form, with its settings in a fenced block: convert it with "node ${TAILORING_DIR}/scripts/ui-check.mjs tailoring --convert"`)
    }
    const match = text.match(FRONT_MATTER)
    if (!match) continue
    const values = parseYaml(root, match[1] ?? '', rel)
    if (typeof values !== 'object' || Array.isArray(values)) {
      throw new NotRunError(`${rel}: the front matter is not a mapping of keys and values`)
    }
    for (const [key, value] of Object.entries(values)) {
      if (!PLUGIN_KEYS.has(key)) continue
      if (key in settings) throw new NotRunError(`${rel}: setting "${key}" is already set by another skill`)
      settings[key] = value
    }
  }
  return settings
}

export function setting(settings, key) {
  if (settings[key] === undefined || settings[key] === null) {
    throw new NotRunError(`setting "${key}" is missing from the tailoring files in ${TAILORING_DIR}/`)
  }
  return settings[key]
}

/** Splits a Markdown file into its YAML front matter and its body. */
export function readFrontMatter(root, rel) {
  const text = readFileSync(path.join(root, rel), 'utf8')
  const match = text.match(FRONT_MATTER)
  if (!match) return { header: null, body: text }
  return { header: parseYaml(root, match[1] ?? '', rel), body: text.slice(match[0].length) }
}

/** Every file under a folder of the project, as paths relative to the project root with forward slashes. */
export function listFiles(root, relDir) {
  const out = []
  const walk = (rel) => {
    const abs = path.join(root, rel)
    if (!existsSync(abs)) return
    for (const name of readdirSync(abs).sort()) {
      if (SKIPPED_DIRS.has(name)) continue
      const child = rel === '' ? name : `${rel}/${name}`
      if (statSync(path.join(root, child)).isDirectory()) walk(child)
      else out.push(child)
    }
  }
  walk(relDir.replace(/\/+$/, ''))
  return out
}

const UNIT_FILE = /^([^.]+)(\.[^.]+)*\.(tsx|jsx)$/
const NOT_A_COMPONENT = /\.(stories|test|spec)\./

/** A component or a story, by its name: older projects keep components in `.js` files with a capital letter. */
export const isComponentFile = (rel) => (/\.(tsx|jsx)$/.test(rel) || /(^|\/)[A-Z][^/]*\.js$/.test(rel)) && !/\.(test|spec)\./.test(rel)

const isNamedAfter = (rel, folder) => /\.[jt]s$/.test(rel) && path.posix.basename(rel).replace(/\.[jt]s$/, '') === folder

/**
 * The components or screens of a folder: one per subfolder that holds a component, a story or a script of its own name, and one per component file directly
 * in it, as existing projects often have: `Button.context.tsx` belongs to `Button`. `rel` is what a finding names, `dir` the folder its stories are relative to.
 */
export function unitsOf(root, relDir) {
  const base = relDir.replace(/\/+$/, '')
  const abs = path.join(root, base)
  if (!existsSync(abs)) return []
  const units = new Map()
  for (const name of readdirSync(abs).sort()) {
    const rel = `${base}/${name}`
    if (statSync(path.join(abs, name)).isDirectory()) {
      if (!SKIPPED_DIRS.has(name) && !name.startsWith('__') && listFiles(root, rel).some((f) => isComponentFile(f) || isNamedAfter(f, name))) units.set(name, { id: name, rel, dir: rel })
      continue
    }
    const id = NOT_A_COMPONENT.test(name) || name.startsWith('index.') ? null : name.match(UNIT_FILE)?.[1]
    const isMain = name === `${id}.tsx` || name === `${id}.jsx`
    const known = units.get(id)
    if (id && (!known || (isMain && known.dir === base))) units.set(id, { id, rel, dir: base })
  }
  return [...units.values()]
}

export function isUnder(rel, dir) {
  const prefix = dir.replace(/\/+$/, '')
  return rel === prefix || rel.startsWith(`${prefix}/`)
}

/** Turns a glob with * and ** into a regular expression on relative paths. */
export function globToRegExp(glob) {
  let re = ''
  for (let i = 0; i < glob.length; i++) {
    const c = glob[i]
    if (c === '*' && glob[i + 1] === '*') {
      re += '.*'
      i++
      if (glob[i + 1] === '/') i++
    } else if (c === '*') re += '[^/]*'
    else if (c === '?') re += '[^/]'
    else re += c.replace(/[.+^${}()|[\]\\]/g, '\\$&')
  }
  return new RegExp(`^${re}$`)
}
