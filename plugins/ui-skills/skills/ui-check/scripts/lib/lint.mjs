// Style and boundary rules that the project's linter does not cover, and the inline disables it counts.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { finding } from './report.mjs'
import { isUnder, listFiles, setting } from './project.mjs'

const CODE = /\.(tsx?|jsx?|mjs|cjs)$/
const STORY_OR_TEST = /\.(stories|test|spec)\.(tsx?|jsx?)$/
const HEX_COLOR = /#[0-9a-fA-F]{3,8}\b/g
const COLOR_FUNCTION = /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/g
const LENGTH = /(?<![\w.#-])(?:\d*\.\d+|\d+)(?:px|rem|em|pt|vh|vw|vmin|vmax|ch|ex)\b/g
const IMPORT = /(?:\bfrom\s*|\bimport\s*\(?\s*)['"]([^'"]+)['"]/g
const DISABLES = [
  { rule: 'UI-D3', re: /\b(?:oxlint|eslint|stylelint)-disable/g, what: 'inline lint disable' },
  { rule: 'UI-D3', re: /@ts-(?:ignore|expect-error|nocheck)\b/g, what: 'type check disable' },
  { rule: 'UI-D3', re: /\b(?:test|it|describe)\.(?:skip|fixme|todo)\(/g, what: 'skipped test' },
  { rule: 'UI-D3', re: /\b(?:maxDiffPixels|maxDiffPixelRatio|threshold)\s*:/g, what: 'per-test visual threshold' },
  { rule: 'UI-A1', re: /\btest\s*:\s*['"](?:off|todo)['"]/g, what: 'accessibility test turned off' },
]

/** Blanks CSS comments while keeping line numbers. */
function stripCssComments(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, ' '))
}

function lineOf(text, index) {
  return text.slice(0, index).split('\n').length
}

function* matches(text, re) {
  re.lastIndex = 0
  for (let m = re.exec(text); m; m = re.exec(text)) yield m
}

export function lintCss(rel, text, ctx) {
  const css = stripCssComments(text)
  const out = []
  const at = (m) => `${rel}:${lineOf(css, m.index)}`
  for (const re of [HEX_COLOR, COLOR_FUNCTION, LENGTH]) {
    for (const m of matches(css, re)) out.push(finding('UI-T3', at(m), `raw value "${m[0]}": use a semantic token`))
  }
  for (const m of matches(css, /var\(\s*--([\w-]+)/g)) {
    if (ctx.primitivePrefixes.some((p) => m[1].startsWith(p))) {
      out.push(finding('UI-T4', at(m), `primitive token "--${m[1]}": use a semantic token`))
    }
  }
  if (!isUnder(rel, ctx.kitDir)) {
    const kitClass = new RegExp(`\\.${ctx.kitClassPrefix.replace(/[-]/g, '\\-')}[\\w-]*`, 'g')
    for (const m of matches(css, kitClass)) {
      out.push(finding('UI-K6', at(m), `selector "${m[0]}" overrides a kit style outside the kit`))
    }
  }
  return out
}

function resolveImport(rel, spec) {
  if (!spec.startsWith('.')) return null
  return path.posix.normalize(path.posix.join(path.posix.dirname(rel), spec))
}

export function lintImports(rel, text, ctx) {
  const out = []
  const storyOrTest = STORY_OR_TEST.test(rel)
  const isView = isUnder(rel, ctx.featuresDir) && !rel.endsWith(ctx.containerSuffix) && !storyOrTest
  const isKitCode = isUnder(rel, ctx.kitDir) && !storyOrTest
  for (const m of matches(text, IMPORT)) {
    const target = resolveImport(rel, m[1])
    if (target === null) continue
    const where = `${rel}:${lineOf(text, m.index)}`
    if (isKitCode && !isUnder(target, ctx.kitDir) && !isUnder(target, ctx.tokensOut)) {
      out.push(finding('UI-K5', where, `the kit imports "${m[1]}" from outside the kit`))
    }
    if (isView && isUnder(target, ctx.dataDir)) {
      out.push(finding('UI-C4', where, `a view imports the data layer ("${m[1]}"): go through a container`))
    }
    if (!isUnder(rel, ctx.prototypeDir) && isUnder(target, ctx.prototypeDir)) {
      out.push(finding('UI-C5', where, `imports "${m[1]}" from the prototype folder`))
    }
  }
  if (!storyOrTest) {
    for (const m of matches(text, /\bstyle=\{\{/g)) {
      out.push(finding('UI-T3', `${rel}:${lineOf(text, m.index)}`, 'inline style: use a class with semantic tokens'))
    }
  }
  return out
}

export function lintDisables(rel, text) {
  const out = []
  for (const { rule, re, what } of DISABLES) {
    for (const m of matches(text, re)) out.push(finding(rule, `${rel}:${lineOf(text, m.index)}`, what))
  }
  return out
}

export function lintContext(settings) {
  return {
    sourceDir: setting(settings, 'source_dir'),
    scanDirs: setting(settings, 'scan_dirs'),
    tokensOut: setting(settings, 'tokens_out'),
    primitivePrefixes: setting(settings, 'primitive_token_prefixes'),
    kitDir: setting(settings, 'kit_dir'),
    kitClassPrefix: setting(settings, 'kit_class_prefix'),
    featuresDir: setting(settings, 'features_dir'),
    containerSuffix: setting(settings, 'container_suffix'),
    dataDir: setting(settings, 'data_dir'),
    prototypeDir: setting(settings, 'prototype_dir'),
  }
}

/** Every violation in the project, or in the files of `scope` only, before the baseline is applied. */
export function lintProject(root, ctx, scope = null) {
  const out = []
  for (const dir of ctx.scanDirs) {
    for (const rel of listFiles(root, dir)) {
      if (scope && !scope.has(rel)) continue
      if (isUnder(rel, ctx.tokensOut)) continue
      const isCss = rel.endsWith('.css')
      if (!isCss && !CODE.test(rel)) continue
      const text = readFileSync(path.join(root, rel), 'utf8')
      out.push(...lintDisables(rel, text))
      if (isCss && isUnder(rel, ctx.sourceDir)) out.push(...lintCss(rel, text, ctx))
      if (!isCss && isUnder(rel, ctx.sourceDir)) out.push(...lintImports(rel, text, ctx))
    }
  }
  return out
}
