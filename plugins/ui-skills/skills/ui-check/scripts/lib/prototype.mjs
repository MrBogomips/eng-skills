// A prototype is thrown away: it uses nothing of the application, the application uses nothing of it, and it is grey.
// Pages, style sheets and code are read each in its own way: what is a comment in one is a path in another.
import path from 'node:path'
import { namedColors } from './color-names.mjs'
import { finding } from './report.mjs'
import { isUnder } from './project.mjs'

/** Files a browser or a bundler starts from, and those they load. */
export const PAGE = /\.(html?|css|tsx?|jsx?|mts|mjs|cjs)$/
const HTML = /\.html?$/

const IMPORT = /(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["']([^"']+)["']/g
const CSS_LOAD = /\burl\(\s*["']?([^"')]+)|@import\s*["']([^"']+)/gi
const CSS_COMMENT = /\/\*[\s\S]*?\*\//g
const HTML_COMMENT = /<!--[\s\S]*?-->/g
const SCRIPT = /(<script\b[^<>]*>)([\s\S]*?)<\/script/gi
const STYLE = /(<style\b[^<>]*>)([\s\S]*?)<\/style/gi
// A link between pages (<a href>) loads nothing, so only these elements count.
const TAG = /<[a-z](?:[^<>"']|"[^"]*"|'[^']*')*>/gi
const LOADER = /^<(?:link|script|img|iframe|source|track|video|audio|embed|object|input|use|image)\b(?![\s\S]*\brel\s*=\s*["']?(?:canonical|next|prev|alternate)\b)/
const LOADED = /(?<![\w-])(?:href|src|data|poster)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))/gi
const STYLE_ATTRIBUTE = /(?<![\w-])style\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))/gi
const PAINT_ATTRIBUTE = /(?<![\w-])(?:fill|stroke|stop-color|color|bgcolor)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))/gi

const blank = (text) => text.replace(/[^\n]/g, ' ')
const blankBody = (all, open, body) => open + blank(body) + all.slice(open.length + body.length)
const valueOf = (m) => m[1] ?? m[2] ?? m[3] ?? ''

/** Line of a position, without reading the text again from the start each time. */
function lineFinder(text) {
  const ends = []
  for (let i = text.indexOf('\n'); i !== -1; i = text.indexOf('\n', i + 1)) ends.push(i)
  return (index) => {
    let low = 0
    let high = ends.length
    while (low < high) {
      const middle = (low + high) >> 1
      if (ends[middle] < index) low = middle + 1
      else high = middle
    }
    return low + 1
  }
}

/** The pieces of a page or of a style sheet that hold CSS, each with its place in the file. */
function stylesOf(rel, text) {
  if (!HTML.test(rel)) return [{ css: `;${text.replace(CSS_COMMENT, blank)}`, at: -1 }]
  const page = text.replace(HTML_COMMENT, blank).replace(SCRIPT, blankBody)
  const out = []
  for (const m of page.matchAll(STYLE)) out.push({ css: `;${m[2].replace(CSS_COMMENT, blank)}`, at: m.index + m[1].length - 1 })
  const markup = page.replace(STYLE, blankBody)
  for (const tag of markup.matchAll(TAG)) {
    const place = (m) => tag.index + m.index + m[0].lastIndexOf(valueOf(m))
    for (const m of tag[0].matchAll(STYLE_ATTRIBUTE)) out.push({ css: `;${valueOf(m)}`, at: place(m) - 1 })
    for (const m of tag[0].matchAll(PAINT_ATTRIBUTE)) out.push({ css: `;color:${valueOf(m)}`, at: place(m) - 7 })
  }
  return out
}

/** What a file loads: the text it names and the path of the project; packages and other sites are left out. */
function* references(rel, text, ctx, resolve) {
  const imports = function* (code, at) {
    for (const m of code.matchAll(IMPORT)) {
      const spec = m[1].replace(/(?<=.)[?#].*$/, '')
      const target = resolve(rel, spec, ctx.aliases) ?? (spec.startsWith('/') ? path.posix.normalize(spec.slice(1)) : null)
      if (target !== null) yield { spec, target, index: at + m.index }
    }
  }
  const file = function* (value, index, inStyle = false) {
    // Bundlers follow an alias in a style sheet too; one that starts with a letter is read as a folder beside the file.
    const alias = inStyle && /^[@~#]/.test(value.trim()) && Object.keys(ctx.aliases).some((prefix) => value.trim().startsWith(prefix))
    const spec = value.trim().replace(alias ? /(?<=.)[?#].*$/ : /[?#].*$/, '')
    if (spec === '' || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(spec)) return
    if (alias) yield { spec, target: resolve(rel, spec, ctx.aliases), index }
    else yield { spec, target: path.posix.normalize(spec.startsWith('/') ? spec.slice(1) : path.posix.join(path.posix.dirname(rel), spec)), index }
  }
  const styles = function* () {
    for (const { css, at } of stylesOf(rel, text)) for (const m of css.matchAll(CSS_LOAD)) yield* file(valueOf(m), Math.max(0, at + m.index), true)
  }
  const tags = function* (markup) {
    for (const tag of markup.matchAll(TAG)) {
      if (!LOADER.test(HTML.test(rel) ? tag[0].toLowerCase() : tag[0])) continue
      for (const m of tag[0].matchAll(LOADED)) yield* file(valueOf(m), tag.index + m.index)
    }
  }
  if (rel.endsWith('.css')) return yield* styles()
  if (!HTML.test(rel)) {
    yield* imports(text, 0)
    return yield* tags(text)
  }
  const page = text.replace(HTML_COMMENT, blank)
  for (const m of page.matchAll(SCRIPT)) yield* imports(m[2], m.index + m[1].length)
  yield* tags(page.replace(STYLE, blankBody).replace(SCRIPT, blankBody))
  yield* styles()
}

const TINT = 16 // how far apart red, green and blue may be, of 255, in a color that still looks grey
const GREY_NAMES = /^(?:black|white|whitesmoke|ghostwhite|snow|ivory|azure|mintcream|floralwhite|aliceblue|lavenderblush|honeydew|gainsboro|silver|(?:dim|dark|light)?gr[ae]y)$/i
const DECLARATION = /(?<=[;{}\s])(?:--[\w-]+|-?[a-z][\w-]*)\s*:([^;{}]*)(?=[;}]|$)/gi
const NOT_COLORS = /url\([^)]*\)|"[^"]*"|'[^']*'/gi
const N = '\\s*(-?[\\d.]+%?)(?:deg|turn|rad)?'
const FUNCTIONS = new RegExp(`(?<![\\w-])(rgba?|hsla?|hwb|oklch|lch)\\(${N}[\\s,]+${N}[\\s,]+${N}`, 'gi')
const spread = (channels) => Math.max(...channels) - Math.min(...channels)
const share = (value) => parseFloat(value) / 100

/** How far a color is from a grey, on the scale of TINT. */
const DISTANCE = {
  hex: (digits) => spread((digits.length < 6 ? [...digits.slice(0, 3)].map((c) => c + c) : digits.slice(0, 6).match(/../g)).map((c) => parseInt(c, 16))),
  rgb: (...channels) => spread(channels.map((c) => (c.endsWith('%') ? share(c) * 255 : parseFloat(c)))),
  hsl: (_, saturation, lightness) => (1 - Math.abs(2 * share(lightness) - 1)) * share(saturation) * 255,
  hwb: (_, white, black) => Math.max(0, 1 - share(white) - share(black)) * 255,
  oklch: (_, chroma) => (chroma.endsWith('%') ? share(chroma) * 0.4 : parseFloat(chroma)) * 800,
  lch: (_, chroma) => (chroma.endsWith('%') ? share(chroma) * 150 : parseFloat(chroma)) * 2,
}

/** Colors in a piece of CSS that are not greys, as text and position. */
function colorsIn(css) {
  const found = namedColors(css).filter((m) => !GREY_NAMES.test(m[0])).map((m) => [m[0], m.index])
  for (const d of css.matchAll(DECLARATION)) {
    const value = d[1].replace(NOT_COLORS, blank)
    const start = d.index + d[0].length - value.length
    for (const m of value.matchAll(/(?<!&)#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b/gi)) {
      if (DISTANCE.hex(m[1]) > TINT) found.push([m[0], start + m.index])
    }
    for (const m of value.matchAll(FUNCTIONS)) {
      if (DISTANCE[m[1].toLowerCase().replace(/a$/, '')](...m.slice(2)) > TINT) found.push([`${m[0]})`, start + m.index])
    }
  }
  return found
}

/** Findings on a file of the prototype. */
export function lintPrototype(rel, text, ctx, resolve) {
  const line = lineFinder(text)
  const out = [...references(rel, text, ctx, resolve)]
    .filter(({ target }) => !isUnder(target, ctx.prototypeDir))
    .map(({ spec, index }) => finding('UI-C5', `${rel}:${line(index)}`, `the prototype uses "${spec}" from outside its folder: it stands alone`))
  if (!HTML.test(rel) && !rel.endsWith('.css')) return out
  for (const { css, at } of stylesOf(rel, text)) {
    for (const [color, index] of colorsIn(css)) {
      out.push(finding('UI-C7', `${rel}:${line(at + index)}`, `"${color}" is not a grey: a prototype uses black, white and greys`))
    }
  }
  return out
}

/** Findings on any other file that loads something of the prototype. */
export function lintUseOfPrototype(rel, text, ctx, resolve) {
  const line = lineFinder(text)
  return [...references(rel, text, ctx, resolve)]
    .filter(({ target }) => isUnder(target, ctx.prototypeDir))
    .map(({ spec, index }) => finding('UI-C5', `${rel}:${line(index)}`, `uses "${spec}" from the prototype folder`))
}
