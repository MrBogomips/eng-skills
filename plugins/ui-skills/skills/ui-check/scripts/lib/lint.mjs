// Style and boundary rules that the project's linter does not cover, and the inline disables it counts.
import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { namedColors } from './color-names.mjs'
import { finding } from './report.mjs'
import { NotRunError } from './outcome.mjs'
import { isUnder, listFiles, setting } from './project.mjs'
import { lintPrototype, lintUseOfPrototype, PAGE } from './prototype.mjs'

/** Rules this check answers, as the baseline names them. */
export const LINT_RULES = new Set(['UI-T3', 'UI-T4', 'UI-K5', 'UI-K6', 'UI-K7', 'UI-K8', 'UI-C4', 'UI-C5', 'UI-C7', 'UI-D3', 'UI-A1'])
export const KIT_TYPES = ['own-kit', 'adopted-library']

export const CODE = /\.(tsx?|jsx?|mjs|cjs)$/
export const STORY_OR_TEST = /\.(stories|test|spec)\.(tsx?|jsx?)$/
export const HEX_COLOR = /#[0-9a-fA-F]{3,8}\b/g
export const COLOR_FUNCTION = /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/g
export const LENGTH = /(?<![\w.#-])(?:\d*\.\d+|\d+)(?:px|rem|em|pt|vh|vw|vmin|vmax|ch|ex)\b/g
export const IMPORT = /(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)['"]([^'"]+)['"]/g
const DISABLES = [
  { rule: 'UI-D3', re: /\b(?:oxlint|eslint|stylelint)-disable/g, what: 'inline lint disable' },
  { rule: 'UI-D3', re: /@ts-(?:ignore|expect-error|nocheck)\b/g, what: 'type check disable' },
  { rule: 'UI-D3', re: /\b(?:test|it|describe)\.(?:skip|fixme|todo)\(/g, what: 'skipped test' },
  { rule: 'UI-D3', re: /\b(?:maxDiffPixels|maxDiffPixelRatio|threshold)\s*:/g, what: 'per-test visual threshold' },
  { rule: 'UI-A1', re: /\btest\s*:\s*['"](?:off|todo)['"]/g, what: 'accessibility test turned off' },
]

/** Blanks CSS comments while keeping line numbers. */
export function stripCssComments(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, ' '))
}

export function lineOf(text, index) {
  return text.slice(0, index).split('\n').length
}

export function* matches(text, re) {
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
  for (const m of namedColors(css)) out.push(finding('UI-T3', at(m), `raw value "${m[0]}": use a semantic token`))
  for (const m of matches(css, /var\(\s*--([\w-]+)/g)) {
    if (ctx.primitivePrefixes.some((p) => m[1].startsWith(p))) {
      out.push(finding('UI-T4', at(m), `primitive token "--${m[1]}": use a semantic token`))
    }
  }
  if (!isUnder(rel, ctx.kitDir) && ctx.kitClassPrefixes.length) {
    const kitClass = new RegExp(`\\.(?:${ctx.kitClassPrefixes.map((p) => p.replace(/[-]/g, '\\-')).join('|')})[\\w-]*`, 'g')
    for (const m of matches(css, kitClass)) {
      out.push(finding('UI-K6', at(m), `selector "${m[0]}" overrides a kit style outside the kit`))
    }
  }
  return out
}

/** Project path an import points to, through the longest alias that matches, as TypeScript does; null for a package. */
function resolveImport(rel, spec, aliases) {
  const alias = Object.keys(aliases).filter((prefix) => spec.startsWith(prefix)).sort((a, b) => b.length - a.length)[0]
  if (alias) return path.posix.normalize(`${aliases[alias]}${spec.slice(alias.length)}`)
  if (!spec.startsWith('.')) return null
  return path.posix.normalize(path.posix.join(path.posix.dirname(rel), spec))
}

export function lintImports(rel, text, ctx) {
  const out = []
  const storyOrTest = STORY_OR_TEST.test(rel)
  const isView = isUnder(rel, ctx.featuresDir) && !rel.endsWith(ctx.containerSuffix) && !storyOrTest
  const isKitCode = isUnder(rel, ctx.kitDir) && !storyOrTest
  for (const m of matches(text, IMPORT)) {
    const where = `${rel}:${lineOf(text, m.index)}`
    const target = resolveImport(rel, m[1], ctx.aliases)
    if (target === null) {
      if (!isUnder(rel, ctx.kitDir) && ctx.kitPackages.some((p) => isUnder(m[1], p))) {
        out.push(finding('UI-K7', where, `imports "${m[1]}" outside the kit: use the kit's component`))
      }
      continue
    }
    if (isKitCode && !isUnder(target, ctx.kitDir) && !isUnder(target, ctx.tokensOut)) {
      out.push(finding('UI-K5', where, `the kit imports "${m[1]}" from outside the kit`))
    }
    if (isView && isUnder(target, ctx.dataDir)) {
      out.push(finding('UI-C4', where, `a view imports the data layer ("${m[1]}"): go through a container`))
    }
  }
  if (!storyOrTest) {
    if (!isUnder(rel, ctx.kitDir) && ctx.kitElements.length) {
      for (const m of matches(text, new RegExp(`<(${ctx.kitElements.join('|')})(?=[\\s/>])`, 'g'))) {
        out.push(finding('UI-K8', `${rel}:${lineOf(text, m.index)}`, `native <${m[1]}> outside the kit: use the kit's component`))
      }
    }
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

/** Packages only the kit may import: the adopted library, or what a kit of its own is built on. */
function kitPackages(settings) {
  const type = settings.kit_type ?? 'own-kit'
  if (!KIT_TYPES.includes(type)) throw new NotRunError(`setting "kit_type" must be one of ${KIT_TYPES.join(', ')}, not "${type}"`)
  const packages = settings.kit_packages ?? []
  if (type === 'adopted-library' && packages.length === 0) {
    throw new NotRunError('setting "kit_packages" must name the packages of the adopted library')
  }
  return packages
}

/** The folder of the prototypes, which may hold nothing else: the style rules do not apply there. */
function prototypeDir(settings) {
  const dir = path.posix.normalize(setting(settings, 'prototype_dir') || '.').replace(/\/$/, '')
  if (dir === '.' || isUnder(setting(settings, 'source_dir'), dir)) {
    throw new NotRunError(`setting "prototype_dir" must name a folder of its own, not "${settings.prototype_dir}"`)
  }
  return dir
}

export function lintContext(settings) {
  return {
    kitPackages: kitPackages(settings),
    aliases: settings.import_aliases ?? {},
    sourceDir: setting(settings, 'source_dir'),
    scanDirs: setting(settings, 'scan_dirs'),
    tokensOut: setting(settings, 'tokens_out'),
    primitivePrefixes: setting(settings, 'primitive_token_prefixes'),
    kitDir: setting(settings, 'kit_dir'),
    kitClassPrefixes: [setting(settings, 'kit_class_prefix')].flat().filter(Boolean),
    kitElements: settings.kit_elements ?? [],
    featuresDir: setting(settings, 'features_dir'),
    containerSuffix: setting(settings, 'container_suffix'),
    dataDir: setting(settings, 'data_dir'),
    prototypeDir: prototypeDir(settings),
  }
}

/** Every violation in the project, or in the files of `scope` only, before the baseline is applied. */
export function lintProject(root, ctx, scope = null) {
  const out = []
  const wanted = (rel) => !scope || scope.has(rel)
  const read = (rel) => readFileSync(path.join(root, rel), 'utf8')
  for (const rel of listFiles(root, ctx.prototypeDir)) {
    if (PAGE.test(rel) && wanted(rel)) out.push(...lintPrototype(rel, read(rel), ctx, resolveImport))
  }
  const scanned = ctx.scanDirs.flatMap((dir) => listFiles(root, dir))
  const known = new Set(scanned.map((rel) => path.posix.normalize(rel)))
  const entryPoints = readdirSync(root, { withFileTypes: true }).filter((e) => e.isFile() && !known.has(e.name)).map((e) => e.name)
  // The project's root holds the entry points: only their use of a prototype is checked there.
  for (const [rel, isScanned] of [...entryPoints.map((name) => [name, false]), ...scanned.map((name) => [name, true])]) {
    if (!PAGE.test(rel) || !wanted(rel) || isUnder(path.posix.normalize(rel), ctx.prototypeDir)) continue
    const text = read(rel)
    out.push(...lintUseOfPrototype(rel, text, ctx, resolveImport))
    const isCss = rel.endsWith('.css')
    if (!isScanned || isUnder(rel, ctx.tokensOut) || (!isCss && !CODE.test(rel))) continue
    out.push(...lintDisables(rel, text))
    if (isCss && isUnder(rel, ctx.sourceDir)) out.push(...lintCss(rel, text, ctx))
    if (!isCss && isUnder(rel, ctx.sourceDir)) out.push(...lintImports(rel, text, ctx))
  }
  return out
}
