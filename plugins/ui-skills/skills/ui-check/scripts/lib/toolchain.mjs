// The Storybook version the plugin supports, and the official skills installed for that version.
import { existsSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { finding } from './report.mjs'
import { NotRunError } from './outcome.mjs'
import { setting } from './project.mjs'

/** The versions the plugin's own checks run with: the first and the last. */
export const PROVED = { first: '11.0.2', last: '11.1.0' }

const numbers = (version) => version.split('-')[0].split('.').map(Number)
const before = (a, b) => {
  const [x, y] = [numbers(a), numbers(b)]
  const i = x.findIndex((n, at) => n !== y[at])
  return i >= 0 && x[i] < y[i]
}
/** Whether the version, a pre-release or not, is inside the proved range. */
export const isProved = (version) => !before(version, PROVED.first) && !before(PROVED.last, version)

const PREVIEWS = ['tsx', 'ts', 'jsx', 'js', 'mjs'].map((ext) => `.storybook/preview.${ext}`)

const SKILLS_SOURCE = 'storybookjs/skills'

function installedVersion(root, name) {
  const require = createRequire(path.join(root, 'package.json'))
  try {
    return JSON.parse(readFileSync(require.resolve(`${name}/package.json`), 'utf8')).version
  } catch {
    throw new NotRunError(`${name} is not installed: install the project's dependencies`)
  }
}

/** Whether an `a11y` object of the text sets `test: 'error'` at its first level, whatever objects it nests. */
export function accessibilityFailsTests(text) {
  for (const m of text.matchAll(/\ba11y\s*:\s*\{/g)) {
    let depth = 1
    let own = ''
    for (let i = m.index + m[0].length; i < text.length && depth > 0; i++) {
      if (text[i] === '{') depth += 1
      else if (text[i] === '}') depth -= 1
      else if (depth === 1) own += text[i]
    }
    if (/\btest\s*:\s*['"]error['"]/.test(own)) return true
  }
  return false
}

/** Whether the preview takes its `a11y` from a variable: the text cannot say what it holds. */
function accessibilityIsImported(root) {
  const rel = PREVIEWS.find((p) => existsSync(path.join(root, p)))
  const text = rel ? readFileSync(path.join(root, rel), 'utf8').replace(/\/\*[\s\S]*?\*\/|(^|[^:])\/\/.*$/gm, '$1') : ''
  return !/\ba11y\s*:\s*\{/.test(text) && /\bparameters\s*:\s*\{[^;]*?\ba11y\s*(?:[,}]|:\s*[A-Za-z_$])/.test(text)
}

/** Accessibility must fail the story tests: a preview that leaves it out only shows the violations. */
function accessibilityFindings(root) {
  const rel = PREVIEWS.find((p) => existsSync(path.join(root, p)))
  if (!rel) return [finding('UI-A1', '.storybook', 'no preview file sets accessibility violations as errors')]
  const text = readFileSync(path.join(root, rel), 'utf8').replace(/\/\*[\s\S]*?\*\/|(^|[^:])\/\/.*$/gm, '$1')
  if (accessibilityFailsTests(text)) return []
  return [finding('UI-A1', `${rel}:1`, "accessibility violations do not fail the story tests: set parameters.a11y.test to 'error'")]
}

export function checkToolchain(root, settings) {
  const major = Number(setting(settings, 'storybook_major'))
  const version = installedVersion(root, 'storybook')
  const imported = accessibilityIsImported(root)
  const out = imported ? [] : accessibilityFindings(root)
  const notes = [`Storybook ${version} installed; supported major version ${major}`]
  if (imported) notes.push("warning: the preview takes a11y from a variable: see for yourself that it sets test: 'error'")
  if (Number(version.split('.')[0]) !== major) {
    out.push(finding('UI-D6', 'package.json', `Storybook ${version} is outside the supported major version ${major}: the checks are not guaranteed`))
  } else if (!isProved(version)) {
    notes.push(`warning: the plugin is proved with Storybook ${PROVED.first} to ${PROVED.last}: with ${version} the story tests and their accessibility results are not guaranteed`)
  }
  const lockRel = 'skills-lock.json'
  if (!existsSync(path.join(root, lockRel))) {
    notes.push('no skills-lock.json: the official Storybook skills are not installed')
    return { findings: out, notes }
  }
  const skills = JSON.parse(readFileSync(path.join(root, lockRel), 'utf8')).skills ?? {}
  for (const [name, entry] of Object.entries(skills)) {
    if (entry.source === SKILLS_SOURCE && entry.ref !== `v${version}`) {
      out.push(finding('UI-D6', lockRel, `skill ${name} is installed for ${entry.ref}, Storybook is ${version}: reinstall the skills`))
    }
  }
  return { findings: out, notes }
}
