// Form of the tailoring files: the values scripts read are the keys of each file's YAML front matter.
// An earlier form kept them in a fenced `yaml settings` block in the body; conversion moves that block verbatim.
import { readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { NotRunError } from './outcome.mjs'
import { FRONT_MATTER, parseYaml, PLUGIN_KEYS, projectRequire, SETTINGS_FENCE, TAILORING_DIR, tailoringFiles } from './project.mjs'
import { finding } from './report.mjs'

const isMapping = (value) => value !== null && typeof value === 'object' && !Array.isArray(value)

/** Findings on the form of every tailoring file, and on keys of the plugin's own that two files set. */
export function inspectTailoring(root) {
  projectRequire(root, 'yaml')
  const out = []
  const owner = {}
  for (const name of tailoringFiles(root)) {
    const rel = `${TAILORING_DIR}/${name}`
    const text = readFileSync(path.join(root, rel), 'utf8')
    if (SETTINGS_FENCE.test(text)) {
      out.push(finding('UI-D7', `${rel}:1`, 'settings in a fenced block, an earlier form: run "ui-check.mjs tailoring --convert"'))
      continue
    }
    const match = text.match(FRONT_MATTER)
    if (!match) continue
    let values
    try {
      values = parseYaml(root, match[1] ?? '', rel)
    } catch (error) {
      out.push(finding('UI-D7', `${rel}:1`, error.message))
      continue
    }
    if (!isMapping(values)) {
      out.push(finding('UI-D7', `${rel}:1`, 'the front matter is not a mapping of keys and values'))
      continue
    }
    for (const key of Object.keys(values).filter((k) => PLUGIN_KEYS.has(k))) {
      if (key in owner) out.push(finding('UI-D7', `${rel}:1`, `setting "${key}" is also set in ${owner[key]}`))
      else owner[key] = rel
    }
  }
  return out
}

/** Rewrites every file in the earlier form, keeping each value, comment and unknown key; returns their paths. */
export function convertTailoring(root) {
  const converted = []
  for (const name of tailoringFiles(root)) {
    const rel = `${TAILORING_DIR}/${name}`
    const abs = path.join(root, rel)
    const text = readFileSync(abs, 'utf8')
    const match = text.match(SETTINGS_FENCE)
    if (!match) continue
    if (FRONT_MATTER.test(text)) {
      throw new NotRunError(`${rel} has both a front matter and a settings block: merge them by hand`)
    }
    parseYaml(root, match[1], rel)
    const body = `${text.slice(0, match.index)}${text.slice(match.index + match[0].length)}`
      .replace(/\n{3,}/g, '\n\n')
      .replace(/^\n+/, '')
    writeFileSync(abs, `---\n${match[1]}---\n\n${body}`)
    converted.push(rel)
  }
  return converted
}
