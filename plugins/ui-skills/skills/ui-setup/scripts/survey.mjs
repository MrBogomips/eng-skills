#!/usr/bin/env node
// Survey of an existing frontend: what is there, with counts and path:line, and no judgement. It needs no tailoring
// and no dependency, writes nothing in the project and prints a Markdown report.
// Usage: survey.mjs [--source <folder>]   (default: src)   Exit status: 0 done, 3 not run.
import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { namedColors } from '../../ui-check/scripts/lib/color-names.mjs'
import { CODE, COLOR_FUNCTION, HEX_COLOR, IMPORT, LENGTH, lineOf, matches, STORY_OR_TEST, stripCssComments } from '../../ui-check/scripts/lib/lint.mjs'
import { EXIT, NOT_RUN } from '../../ui-check/scripts/lib/outcome.mjs'
import { listFiles } from '../../ui-check/scripts/lib/project.mjs'
import { startRun } from '../../ui-check/scripts/lib/trace.mjs'

const PLACES = 8
const STACK = {
  framework: ['react', '@angular/core', 'vue', 'svelte', 'next', 'preact', 'solid-js'],
  language: ['typescript'],
  build: ['vite', 'webpack', '@angular/cli', 'parcel', 'esbuild', '@rspack/core'],
  tests: ['vitest', 'jest', '@playwright/test', 'cypress', '@testing-library/react'],
  stories: ['storybook'],
  tokens: ['@terrazzo/cli', 'style-dictionary'],
  styles: ['tailwindcss', 'sass', 'less', 'styled-components', '@emotion/react', '@vanilla-extract/css'],
  lint: ['eslint', 'oxlint', '@biomejs/biome', 'stylelint'],
}
const OTHER_STYLES = /\.(scss|sass|less|styl)$/
const COMPONENT = /^(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:function\s+([A-Z]\w*)|const\s+([A-Z]\w*)\s*(?::[^=\n]+)?=\s*(?:(?:React\.)?(?:memo|forwardRef)\b|(?:async\s*)?(?:(?:<[^()=]*>\s*)?\([^)]*\)|\w+)\s*(?::[^=\n]+)?=>|function\b))/gm
const NATIVE = /<(button|input|select|textarea|dialog|table|a)\b/g
const CALL = /\b(?:fetch|axios(?:\.\w+)?|XMLHttpRequest)\s*(?:<[^();]*>\s*)?\(/g
const STYLE = /\bstyle=\{/g
const DECLARATION = /(?<=(?:^|[{;}])\s*)(--[\w-]+)\s*:\s*([^;}]+)/g

const cell = (text) => String(text).replace(/\|/g, '\\|').replace(/\s+/g, ' ').trim()
const code = (text) => `\`${cell(text)}\``
const places = (list) => list.slice(0, PLACES).map(code).join(', ') + (list.length > PLACES ? `, and ${list.length - PLACES} more` : '')
const table = (head, rows, none) =>
  rows.length ? [`| ${head.join(' | ')} |`, `|${head.map(() => '---').join('|')}|`, ...rows.map((r) => `| ${r.join(' | ')} |`)] : [none]
const push = (map, key, value) => map.set(key, [...(map.get(key) ?? []), value])
const byCount = (map) => [...map].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]))

function commitOf(root) {
  const git = (args) => spawnSync('git', args, { cwd: root, encoding: 'utf8' })
  const head = git(['rev-parse', '--short', 'HEAD'])
  if (head.status !== 0) return 'unknown'
  return `${head.stdout.trim()}${git(['status', '--porcelain']).stdout.trim() ? ', with uncommitted changes' : ''}`
}

function stackOf(root) {
  const file = path.join(root, 'package.json')
  if (!existsSync(file)) return []
  const manifest = JSON.parse(readFileSync(file, 'utf8'))
  const versions = { ...manifest.dependencies, ...manifest.devDependencies }
  return Object.entries(STACK).map(([kind, names]) => {
    const found = names.filter((n) => versions[n]).map((n) => `${n} ${versions[n]}`)
    return [kind, found.join(', ') || 'none found']
  })
}

/** What one file holds, added to the survey. */
function readFile(root, rel, s) {
  const raw = readFileSync(path.join(root, rel), 'utf8')
  const isCss = rel.endsWith('.css')
  const text = isCss ? stripCssComments(raw) : raw
  const at = (index) => `${rel}:${lineOf(text, index)}`
  const declarations = isCss ? [...text.matchAll(DECLARATION)] : []
  for (const m of declarations) s.variables.push({ name: m[1], value: m[2].trim(), where: at(m.index) })
  const inDeclaration = (i) => declarations.some((m) => i >= m.index && i < m.index + m[0].length)
  const counts = { variables: 0, raw: 0 }
  for (const m of text.matchAll(/var\(\s*(--[\w-]+)/g)) {
    s.uses.set(m[1], (s.uses.get(m[1]) ?? 0) + 1)
    counts.variables += 1
  }
  const rawValues = [[s.colors, HEX_COLOR], [s.colors, COLOR_FUNCTION], ...(isCss ? [[s.lengths, LENGTH], [s.colors, null]] : [])]
  for (const [group, re] of rawValues) {
    for (const m of re ? matches(text, re) : namedColors(text)) {
      if (inDeclaration(m.index)) continue
      const value = re === COLOR_FUNCTION ? text.slice(m.index, text.indexOf(')', m.index) + 1) : m[0]
      push(group, value.toLowerCase().replace(/\s+/g, ' '), at(m.index))
      counts.raw += 1
    }
  }
  if (counts.variables + counts.raw > 0) s.adoption.push([code(rel), counts.variables, counts.raw])
  if (isCss) return
  for (const m of matches(text, IMPORT)) push(s.imports, rel, m[1])
  for (const m of matches(text, STYLE)) s.inline.push(at(m.index))
  for (const m of matches(text, CALL)) s.calls.push(at(m.index))
  for (const m of matches(text, NATIVE)) push(s.native, `<${m[1]}>`, at(m.index))
  if (/\.(tsx|jsx)$/.test(rel)) {
    for (const m of matches(text, COMPONENT)) s.components.push({ name: m[1] ?? m[2], rel, where: at(m.index + m[0].search(/\S/)) })
  }
}

/** Files that import a component's file, by its relative path or by the end of an alias. */
function importers(s, component) {
  const target = component.rel.replace(/\.\w+$/, '').replace(/\/index$/, '')
  const hits = [...s.imports].filter(([from, specs]) => from !== component.rel && specs.some((spec) => {
    const clean = spec.replace(/\.(tsx?|jsx?)$/, '').replace(/\/index$/, '')
    if (clean.startsWith('.')) return path.posix.join(path.posix.dirname(from), clean) === target
    const tail = clean.replace(/^[@~]?\//, '')
    return tail !== clean && target.endsWith(`/${tail}`)
  }))
  return hits.length
}

function report(root, source, files, s) {
  const isRead = (f) => f.endsWith('.css') || (CODE.test(f) && !STORY_OR_TEST.test(f))
  const read = files.filter(isRead)
  const others = new Map()
  for (const f of files.filter((x) => !isRead(x))) push(others, STORY_OR_TEST.test(f) ? 'stories and tests' : path.extname(f) || path.basename(f), f)
  for (const rel of read) readFile(root, rel, s)
  const values = (group) => byCount(group).map(([value, list]) => [code(value), list.length, places(list)])
  const styles = files.filter((f) => OTHER_STYLES.test(f)).length
  const total = (group) => [...group.values()].reduce((n, list) => n + list.length, 0)
  return [
    `Survey · ${new Date().toISOString().slice(0, 10)} · scope: ${source} · commit: ${commitOf(root)}`,
    '', '## Stack', '', ...table(['What', 'Found in package.json'], stackOf(root), 'No package.json.'),
    '', `## Components (${s.components.length})`, '',
    ...table(['Component', 'Where', 'Files that import its file'], s.components.map((c) => [c.name, code(c.where), importers(s, c)]), 'None found.'),
    '', '## Native elements', '', ...table(['Element', 'Count', 'Where'], values(s.native).map(([v, ...r]) => [v, ...r]), 'None found.'),
    '', `## Style variables (${s.variables.length})`, '',
    ...table(['Variable', 'Value', 'Where', 'Uses'], s.variables.map((v) => [code(v.name), code(v.value), code(v.where), s.uses.get(v.name) ?? 0]), 'None declared.'),
    '', `## Colors written by hand (${total(s.colors)})`, '', ...table(['Value', 'Count', 'Where'], values(s.colors), 'None found.'),
    '', `## Lengths written by hand (${total(s.lengths)})`, '', ...table(['Value', 'Count', 'Where'], values(s.lengths), 'None found.'),
    '', '## Variables and hand-written values by file', '', ...table(['File', 'Uses of variables', 'Values written by hand'], s.adoption, 'None found.'),
    '', `## Inline styles (${s.inline.length})`, '', s.inline.length ? places(s.inline) : 'None found.',
    '', `## Calls to an API (${s.calls.length})`, '', s.calls.length ? places(s.calls) : 'None found.',
    '', '## Coverage', '',
    `- read in full: ${read.length} files under \`${source}\` (\`.css\` and code, without stories and tests)`,
    `- not read: ${byCount(others).map(([kind, list]) => `${list.length} \`${kind}\``).join(', ') || 'none'}`,
    ...(styles ? [`- ${styles} style files in a language the survey does not read: their values are not in the counts`] : []),
    '- found by pattern, not by running the project: color names outside .css files, values inside class names and components built at run time are not counted',
  ].join('\n')
}

function main(args) {
  const i = args.indexOf('--source')
  const given = i >= 0 ? args[i + 1] ?? '' : 'src'
  const source = given && path.posix.normalize(given).replace(/\/+$/, '')
  const root = process.cwd()
  if (!source || !existsSync(path.join(root, source))) {
    console.error(`survey: not run (no folder "${source}": name the source folder with --source)`)
    return EXIT[NOT_RUN]
  }
  const s = { components: [], native: new Map(), variables: [], uses: new Map(), colors: new Map(), lengths: new Map(), adoption: [], inline: [], calls: [], imports: new Map() }
  console.log(report(root, source, listFiles(root, source === '.' ? '' : source), s))
  return 0
}

const trace = startRun({ skill: 'ui-setup', script: 'skills/ui-setup/scripts/survey.mjs' })
process.exitCode = main(process.argv.slice(2))
trace.end(process.exitCode)
