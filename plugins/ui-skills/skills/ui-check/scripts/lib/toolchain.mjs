// The Storybook version the plugin supports, and the official skills installed for that version.
import { existsSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { finding } from './report.mjs'
import { NotRunError } from './outcome.mjs'
import { setting } from './project.mjs'

const PREVIEWS = ['tsx', 'ts', 'jsx', 'js', 'mjs'].map((ext) => `.storybook/preview.${ext}`)
const A11Y_ERROR = /\ba11y\s*:\s*\{[^}]*\btest\s*:\s*['"]error['"]/

const SKILLS_SOURCE = 'storybookjs/skills'

function installedVersion(root, name) {
  const require = createRequire(path.join(root, 'package.json'))
  try {
    return JSON.parse(readFileSync(require.resolve(`${name}/package.json`), 'utf8')).version
  } catch {
    throw new NotRunError(`${name} is not installed: install the project's dependencies`)
  }
}

/** Accessibility must fail the story tests: a preview that leaves it out only shows the violations. */
function accessibilityFindings(root) {
  const rel = PREVIEWS.find((p) => existsSync(path.join(root, p)))
  if (!rel) return [finding('UI-A1', '.storybook', 'no preview file sets accessibility violations as errors')]
  const text = readFileSync(path.join(root, rel), 'utf8').replace(/\/\*[\s\S]*?\*\/|^\s*\/\/.*$/gm, '')
  return A11Y_ERROR.test(text) ? [] : [finding('UI-A1', `${rel}:1`, "accessibility violations do not fail the story tests: set parameters.a11y.test to 'error'")]
}

export function checkToolchain(root, settings) {
  const major = Number(setting(settings, 'storybook_major'))
  const version = installedVersion(root, 'storybook')
  const out = accessibilityFindings(root)
  const notes = [`Storybook ${version} installed; supported major version ${major}`]
  if (Number(version.split('.')[0]) !== major) {
    out.push(finding('UI-D6', 'package.json', `Storybook ${version} is outside the supported major version ${major}: the checks are not guaranteed`))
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
