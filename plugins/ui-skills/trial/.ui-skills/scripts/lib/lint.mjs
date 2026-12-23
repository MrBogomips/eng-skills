// Style and boundary rules that the project's linter does not cover, and the inline disables it counts.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { namedColors } from './color-names.mjs'
import { finding } from './report.mjs'
import { NotRunError } from './outcome.mjs'
import { isUnder, listFiles, setting } from './project.mjs'

/** Rules this check answers, as the baseline names them. */
export const LINT_RULES = new Set(['UI-T3', 'UI-T4', 'UI-K5', 'UI-K6', 'UI-K7', 'UI-K8', 'UI-C4', 'UI-C5', 'UI-D3', 'UI-A1'])
export const KIT_TYPES = ['own-kit', 'adopted-library']

export const CODE = /\.(tsx?|jsx?|mjs|cjs)$/
export const STORY_OR_TEST = /\.(stories|test|spec)\.(tsx?|jsx?)$/
export const HEX_COLOR = /#[0-9a-fA-F]{3,8}\b/g
export const COLOR_FUNCTION = /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/g
export const LENGTH = /(?<![\w.#-])(?:\d*\.\d+|\d+)(?:px|rem|em|pt|vh|vw|vmin|vmax|ch|ex)\b/g
export const IMPORT = /(?:\bfrom\s*|\bimport\s*\(?\s*)['"]([^'"]+)['"]/g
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
    if (isUnder(target, ctx.prototypeDir)) {
      out.push(finding('UI-C5', where, `imports "${m[1]}" from the prototype folder`))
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

const PAGE = /\.(html?|css|tsx?|jsx?|mjs|cjs)$/
const REFERENCE = /(?<![\w@])(?:from\s*|import\s*\(?\s*)["']([^"']+)["']|\b(?:href|src)\s*=\s*["']([^"']+)["']|(?:\burl\(\s*["']?|@import\s+["'])([^"')]+)/g

/** A prototype is thrown away: no rule on style holds for it, but it takes nothing of the application. */
export function lintPrototype(rel, text, ctx) {
  const out = []
  for (const m of matches(text, REFERENCE)) {
    const spec = (m[1] ?? m[2] ?? m[3]).trim().replace(/[?#].*$/, '')
    if (spec === '' || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(spec)) continue
    const fromRoot = spec.startsWith('/')
    // In a page and in a style sheet a bare name is a file beside it; in code it is a package.
    const local = m[1] || Object.keys(ctx.aliases).some((prefix) => spec.startsWith(prefix)) ? spec : spec.replace(/^(?!\.)/, './')
    const target = fromRoot ? path.posix.normalize(spec.slice(1)) : resolveImport(rel, local, ctx.aliases)
    if (target === null || isUnder(target, ctx.prototypeDir)) continue
    if ([ctx.sourceDir, ctx.kitDir, ctx.tokensOut].some((d) => isUnder(target, d))) {
      out.push(finding('UI-C5', `${rel}:${lineOf(text, m.index)}`, `the prototype uses "${spec}" of the application: it stands alone`))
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
    prototypeDir: setting(settings, 'prototype_dir'),
  }
}

/** Every violation in the project, or in the files of `scope` only, before the baseline is applied. */
export function lintProject(root, ctx, scope = null) {
  const out = []
  for (const rel of listFiles(root, ctx.prototypeDir)) {
    if ((scope && !scope.has(rel)) || !PAGE.test(rel)) continue
    out.push(...lintPrototype(rel, readFileSync(path.join(root, rel), 'utf8'), ctx))
  }
  for (const dir of ctx.scanDirs) {
    for (const rel of listFiles(root, dir)) {
      if (isUnder(rel, ctx.prototypeDir)) continue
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
