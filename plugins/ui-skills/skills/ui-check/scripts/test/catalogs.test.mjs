// The plugin's own consistency: the severities the scripts report equal the rule catalogs, and every check
// answers rules that exist. Runs only from the plugin repository, where the catalogs are.
import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { SEVERITY } from '../lib/rules.mjs'
import { parseYaml, PLUGIN_KEYS } from '../lib/project.mjs'

const skillsDir = path.join(import.meta.dirname, '..', '..', '..')
const skills = readdirSync(skillsDir).filter((s) => existsSync(path.join(skillsDir, s, 'references', 'rules.md')))

function catalog() {
  const rules = {}
  for (const skill of skills) {
    const text = readFileSync(path.join(skillsDir, skill, 'references', 'rules.md'), 'utf8')
    for (const m of text.matchAll(/^\| (UI-[A-Z]\d+) \| (high|medium|low) \|/gm)) {
      assert.equal(rules[m[1]], undefined, `${m[1]} is defined twice`)
      rules[m[1]] = m[2]
    }
  }
  return rules
}

test('the severities in the scripts equal the rule catalogs', () => {
  assert.deepEqual(SEVERITY, catalog())
})

test('the keys the scripts own equal the keys of the tailoring templates', () => {
  const keys = new Set()
  const withTemplate = readdirSync(skillsDir).filter((s) => existsSync(path.join(skillsDir, s, 'assets', 'tailoring.md')))
  for (const skill of withTemplate) {
    const rel = path.join(skill, 'assets', 'tailoring.md')
    const text = readFileSync(path.join(skillsDir, rel), 'utf8')
    for (const key of Object.keys(parseYaml(process.cwd(), text.match(/^---\n([\s\S]*?)\n---/)[1], rel))) keys.add(key)
  }
  assert.deepEqual([...PLUGIN_KEYS].sort(), [...keys].sort())
})

test('every check answers rules of the catalogs', () => {
  const rules = catalog()
  for (const skill of skills) {
    const rel = path.join(skill, 'references', 'checks.md')
    const text = readFileSync(path.join(skillsDir, rel), 'utf8')
    const header = parseYaml(process.cwd(), text.match(/^---\n([\s\S]*?)\n---/)[1], rel)
    assert.ok(header.checks.length > 0, rel)
    for (const check of header.checks) {
      for (const rule of check.rules) assert.ok(rules[rule], `${rel}: check ${check.id} cites unknown rule ${rule}`)
    }
  }
})
