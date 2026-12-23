// A prototype is thrown away: it uses nothing of the application, the application uses nothing of it, and it is grey.
import path from 'node:path'
import { namedColors } from './color-names.mjs'
import { finding } from './report.mjs'
import { isUnder } from './project.mjs'

/** Files a browser or a bundler starts from, and those they load. */
export const PAGE = /\.(html?|css|tsx?|jsx?|mts|mjs|cjs)$/
// Links between pages (<a href>) are matched first and skipped: they load nothing.
const REFERENCE = /<a\b[^>]*>|(?<![\w@])(?:from\s*|import\s*(?:\(\s*)?)["']([^"']+)["']|\b(?:href|src)\s*=\s*["']([^"']+)["']|(?:\burl\(\s*["']?|@import\s+["'])([^"')]+)/g
const COMMENT = /<!--[\s\S]*?-->|\/\*[\s\S]*?\*\//g
const STYLE_ZONE = /<style\b[^>]*>([\s\S]*?)<\/style>|\bstyle\s*=\s*(?:"([^"]*)"|'([^']*)')|\b(?:fill|stroke|color|bgcolor)\s*=\s*["']([^"']*)["']/gi
const HEX = /(?<=[\s:,(])#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b/gi
const RGB = /\brgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/gi
const HSL = /\bhsla?\(\s*[\d.]+(?:deg)?[\s,]+([\d.]+)/gi
const DECLARED = /:[^;{}]*/g
const GREY_NAMES = /^(?:black|white|whitesmoke|gainsboro|silver|(?:dim|dark|light)?gr[ae]y)$/i
const TINT = 16 // how far apart red, green and blue may be in a color that still looks grey

const blank = (text) => text.replace(/[^\n]/g, ' ')
const lineOf = (text, index) => text.slice(0, index).split('\n').length

/** What a file loads or links to, as paths of the project; a package or another site is left out. */
function* references(rel, text, ctx, resolve) {
  for (const m of text.replace(COMMENT, blank).matchAll(REFERENCE)) {
    const spec = (m[1] ?? m[2] ?? m[3] ?? '').trim().replace(/[?#].*$/, '')
    if (spec === '' || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(spec)) continue
    // Code names a package with a bare name; a page or a style sheet names a file beside it.
    const aliased = Object.keys(ctx.aliases).some((prefix) => spec.startsWith(prefix))
    const local = m[1] || aliased ? spec : spec.replace(/^(?!\.)/, './')
    const target = spec.startsWith('/') && !aliased ? path.posix.normalize(spec.slice(1)) : resolve(rel, local, ctx.aliases)
    if (target !== null) yield { spec, target, line: lineOf(text, m.index) }
  }
}

/** The style in a page or a style sheet, in place, with everything else blanked. */
function styleOf(rel, text) {
  const clean = text.replace(COMMENT, blank)
  if (rel.endsWith('.css')) return clean
  const out = [...blank(text)]
  for (const m of clean.matchAll(STYLE_ZONE)) {
    const css = m[1] ?? m[2] ?? m[3] ?? m[4]
    const start = m.index + m[0].indexOf(css, m[0].search(/[>=]/))
    // An attribute that takes a color is read as a declaration of its own.
    const before = m[4] === undefined ? ';' : ' color:'
    out.splice(Math.max(0, start - before.length), before.length, ...before)
    out.splice(start, css.length, ...css)
    out[start + css.length] = ';'
  }
  return out.join('')
}

const apart = (channels) => Math.max(...channels) - Math.min(...channels) > TINT
const channelsOf = (hex) => (hex.length < 6 ? [...hex.slice(0, 3)].map((c) => c + c) : hex.slice(0, 6).match(/../g)).map((c) => parseInt(c, 16))

/** The first color of each line that is not a grey: one is enough to say so. */
function colorsIn(css) {
  const found = namedColors(css).filter((m) => !GREY_NAMES.test(m[0])).map((m) => [m[0], m.index])
  for (const d of css.matchAll(DECLARED)) {
    for (const m of d[0].matchAll(HEX)) if (apart(channelsOf(m[1]))) found.push([m[0], d.index + m.index])
    for (const m of d[0].matchAll(RGB)) if (apart(m.slice(1, 4).map(Number))) found.push([`${m[0]})`, d.index + m.index])
    for (const m of d[0].matchAll(HSL)) if (Number(m[1]) > 10) found.push([`${m[0]})`, d.index + m.index])
  }
  return found
}

/** Findings on a file of the prototype. */
export function lintPrototype(rel, text, ctx, resolve) {
  const out = []
  for (const { spec, target, line } of references(rel, text, ctx, resolve)) {
    if (!isUnder(target, ctx.prototypeDir)) {
      out.push(finding('UI-C5', `${rel}:${line}`, `the prototype uses "${spec}" from outside its folder: it stands alone`))
    }
  }
  if (!/\.(html?|css)$/.test(rel)) return out
  for (const [color, index] of colorsIn(styleOf(rel, text))) {
    out.push(finding('UI-C7', `${rel}:${lineOf(text, index)}`, `"${color}" is not a grey: a prototype uses black, white and greys`))
  }
  return out
}

/** Findings on any other file that loads something of the prototype. */
export function lintUseOfPrototype(rel, text, ctx, resolve) {
  return [...references(rel, text, ctx, resolve)]
    .filter(({ target }) => isUnder(target, ctx.prototypeDir))
    .map(({ spec, line }) => finding('UI-C5', `${rel}:${line}`, `uses "${spec}" from the prototype folder`))
}
