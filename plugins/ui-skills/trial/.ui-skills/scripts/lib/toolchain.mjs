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

const COMMENTS = /\/\*[\s\S]*?\*\/|(^|[^:])\/\/.*$/gm

/** What an object literal holds at its first level: `start` is the index after its opening brace. */
function firstLevel(text, start) {
  let depth = 1
  let own = ''
  for (let i = start; i < text.length && depth > 0; i++) {
    if (text[i] === '{') depth += 1
    else if (text[i] === '}') depth -= 1
    else if (depth === 1) own += text[i]
  }
  return own
}

/** Whether an `a11y` object of the text, a property or a variable, sets `test: 'error'` at its first level. */
export function accessibilityFailsTests(text) {
  return [...text.matchAll(/\ba11y\s*(?::|(?::\s*[\w.]+\s*)?=)\s*\{/g)]
    .some((m) => /\btest\s*:\s*['"]error['"]/.test(firstLevel(text, m.index + m[0].length)))
}

/** Whether `parameters` takes its `a11y` from another module: the text of the preview cannot say what it holds. */
function accessibilityIsImported(text) {
  return [...text.matchAll(/\bparameters\s*:\s*\{/g)].some((m) => {
    const own = firstLevel(text, m.index + m[0].length).match(/(?:^|,)\s*a11y\s*(?::\s*([\w$]+)\s*)?(?=,|$)/)
    return own && new RegExp(`\\bimport\\b[^;'"]*(?<![\\w$])${(own[1] ?? 'a11y').replace(/\$/g, '\\$&')}(?![\\w$])[^;'"]*\\bfrom\\b`).test(text)
  })
}

/** Accessibility must fail the story tests: a preview that leaves it out only shows the violations. */
function accessibility(root) {
  const rel = PREVIEWS.find((p) => existsSync(path.join(root, p)))
  if (!rel) return { findings: [finding('UI-A1', '.storybook', 'no preview file sets accessibility violations as errors')], notes: [] }
  const text = readFileSync(path.join(root, rel), 'utf8').replace(COMMENTS, '$1')
  if (accessibilityFailsTests(text)) return { findings: [], notes: [] }
  if (accessibilityIsImported(text)) return { findings: [], notes: ["warning: the preview imports its a11y: see for yourself that it sets test: 'error'"] }
  return { findings: [finding('UI-A1', `${rel}:1`, "accessibility violations do not fail the story tests: set parameters.a11y.test to 'error'")], notes: [] }
}

export function checkToolchain(root, settings) {
  const major = Number(setting(settings, 'storybook_major'))
  const version = installedVersion(root, 'storybook')
  const { findings: out, notes: warnings } = accessibility(root)
  const notes = [`Storybook ${version} installed; supported major version ${major}`, ...warnings]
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
