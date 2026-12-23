// Coverage of the written contracts and state matrices by stories that run at least one assertion.
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { finding } from './report.mjs'
import { readFrontMatter, setting, unitsOf } from './project.mjs'

/** What the baseline may freeze: what is older than the setup, with nothing written about it: components, screens, error codes. */
export const FREEZABLE = new Set(['UI-K1', 'UI-K2', 'UI-C2', 'UI-C8'])
export const missing = (rule, where, message) => ({ ...finding(rule, where, message), absent: true })

export const PATHS = ['composition', 'component', 'new-flow']
const CONTRACT_SECTIONS = ['Props', 'Events', 'Keyboard and focus']
const KEYBOARD = /\buserEvent\.(?:keyboard|tab)\(/

/** Splits a CSF file into its named story exports, each with the text of its definition. */
export function storyExports(text) {
  const out = new Map()
  const heads = [...text.matchAll(/^export const (\w+)\s*=/gm)]
  heads.forEach((m, i) => {
    const end = i + 1 < heads.length ? heads[i + 1].index : text.length
    out.set(m[1], text.slice(m.index, end))
  })
  return out
}

/** Checks that `File.stories.tsx#Export`, relative to `dir`, is a story that runs at least one assertion. */
export function checkStory(root, dir, ref, { keyboard = false } = {}) {
  const [file, name] = String(ref ?? '').split('#')
  if (!file || !name) return `story "${ref}" is not in the form File.stories.tsx#Export`
  const rel = path.posix.join(dir, file)
  if (!existsSync(path.join(root, rel))) return `story file ${rel} not found`
  const story = storyExports(readFileSync(path.join(root, rel), 'utf8')).get(name)
  if (!story) return `story ${name} not found in ${rel}`
  if (!/\bplay\s*[:(]/.test(story) || !/\bexpect\(/.test(story)) return `story ${rel}#${name} runs no assertion`
  if (keyboard && !KEYBOARD.test(story)) return `story ${rel}#${name} does not drive the keyboard`
  return null
}

function entries(header, key) {
  return Array.isArray(header?.[key]) ? header[key] : []
}

function checkContract(root, rel, header, body) {
  const out = []
  const where = `${rel}:1`
  for (const key of ['component', 'source']) {
    if (!header?.[key]) out.push(finding('UI-K2', where, `contract without "${key}"`))
  }
  for (const key of ['variants', 'states', 'keyboard']) {
    if (!Array.isArray(header?.[key])) out.push(finding('UI-K2', where, `contract without a "${key}" list`))
  }
  for (const section of CONTRACT_SECTIONS) {
    if (!new RegExp(`^## ${section}\\s*$`, 'm').test(body)) {
      out.push(finding('UI-K2', where, `contract without a "## ${section}" section`))
    }
  }
  if (!header?.source) return out
  // The source is the component's folder, or its file when the kit is a flat folder.
  const source = String(header.source)
  const storiesDir = /\.\w+$/.test(source) ? path.posix.dirname(source) : source
  for (const key of ['variants', 'states']) {
    for (const e of entries(header, key)) {
      const problem = checkStory(root, storiesDir, e?.story)
      if (problem) out.push(finding('UI-K3', where, `${key.slice(0, -1)} "${e?.id}": ${problem}`))
    }
  }
  for (const e of entries(header, 'keyboard')) {
    const problem = checkStory(root, storiesDir, e?.story, { keyboard: true })
    if (problem) out.push(finding('UI-K4', where, `keyboard "${e?.id}": ${problem}`))
  }
  return out
}

function checkProposal(root, proposalsDir, component) {
  const rel = `${proposalsDir}/${component}.md`
  if (!existsSync(path.join(root, rel))) return [finding('UI-K1', rel, `no extension proposal for "${component}"`)]
  const { header } = readFrontMatter(root, rel)
  return ['closest', 'approved_by', 'approved_on']
    .filter((key) => !header?.[key])
    .map((key) => finding('UI-K1', `${rel}:1`, `proposal without "${key}"`))
}

const kebab = (name) => name.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase()

/** The proposal of a component of the kit. Only its absence can be frozen: a component older than the setup has none. */
function proposalOf(root, proposalsDir, name, rel) {
  const file = `${proposalsDir}/${name}.md`
  if (existsSync(path.join(root, file))) return checkProposal(root, proposalsDir, name)
  return [missing('UI-K1', rel, `new kit component with no approved proposal (${file})`)]
}

/** Step 1: contracts and stories come later, but a new kit component already needs an approved proposal. */
export function checkProposals(root, settings) {
  const proposalsDir = setting(settings, 'proposals_dir')
  return unitsOf(root, setting(settings, 'kit_dir')).flatMap(({ id, rel }) => proposalOf(root, proposalsDir, kebab(id), rel))
}

export function checkKit(root, settings) {
  const kitDir = setting(settings, 'kit_dir')
  const contractsDir = setting(settings, 'contracts_dir')
  const proposalsDir = setting(settings, 'proposals_dir')
  const out = []
  const units = unitsOf(root, kitDir)
  const contracted = new Map()
  const contracts = existsSync(path.join(root, contractsDir))
    ? readdirSync(path.join(root, contractsDir)).filter((n) => n.endsWith('.md')).sort()
    : []
  for (const name of contracts) {
    const rel = `${contractsDir}/${name}`
    const { header, body } = readFrontMatter(root, rel)
    out.push(...checkContract(root, rel, header, body))
    const source = String(header?.source ?? '').replace(/\/+$/, '')
    if (source) contracted.set(source, [...(contracted.get(source) ?? []), header.component ?? null])
    if (header?.component && !units.some((u) => u.rel === source)) out.push(...checkProposal(root, proposalsDir, header.component))
  }
  for (const { id, rel } of units) {
    for (const name of contracted.get(rel) ?? [null]) out.push(...proposalOf(root, proposalsDir, name ?? kebab(id), rel))
    if (!contracted.has(rel)) out.push(missing('UI-K2', rel, `kit component ${id} has no contract in ${contractsDir}/`))
  }
  return out
}

function checkMatrix(root, rel, header, featureDir) {
  const where = `${rel}:1`
  const out = []
  if (!PATHS.includes(header?.path)) out.push(finding('UI-C2', where, `path must be one of ${PATHS.join(', ')}`))
  for (const key of ['approved_by', 'approved_on']) {
    if (!header?.[key]) out.push(finding('UI-C2', where, `matrix and path not approved: "${key}" is empty`))
  }
  const states = entries(header, 'states')
  if (states.length === 0) out.push(finding('UI-C2', where, 'matrix without states'))
  for (const s of states) {
    const problem = checkStory(root, featureDir, s?.story)
    if (problem) out.push(finding('UI-C3', where, `state "${s?.id}": ${problem}`))
  }
  return out
}

export function checkFeatures(root, settings) {
  const featuresDir = setting(settings, 'features_dir')
  const matricesDir = setting(settings, 'matrices_dir')
  const out = []
  for (const feature of unitsOf(root, featuresDir)) {
    const rel = `${matricesDir}/${feature.id}/states.md`
    if (!existsSync(path.join(root, rel))) {
      out.push(missing('UI-C2', feature.rel, `feature without a state matrix (${rel})`))
      continue
    }
    const { header } = readFrontMatter(root, rel)
    out.push(...checkMatrix(root, rel, header, feature.dir))
  }
  return out
}

/** Reads the declared path of a feature, or null when it has no matrix. */
export function declaredPath(root, settings, feature) {
  const rel = `${setting(settings, 'matrices_dir')}/${feature}/states.md`
  if (!existsSync(path.join(root, rel))) return null
  return readFrontMatter(root, rel).header?.path ?? null
}
