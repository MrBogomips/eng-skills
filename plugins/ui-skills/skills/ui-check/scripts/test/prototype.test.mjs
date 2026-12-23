// A prototype stands apart: nothing of the application in it, nothing of it in the application, and none of the rules
// on style, which a grey throwaway page would only break.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lintContext, lintProject } from '../lib/lint.mjs'
import { NotRunError } from '../lib/outcome.mjs'
import { project, SETTINGS } from './helpers.mjs'

const APART = { ...SETTINGS, prototype_dir: 'prototypes' }
const lint = (files, settings = APART, scope = null) => lintProject(project(files), lintContext(settings), scope).map((f) => `${f.rule} ${f.where}`)

const GREY = `<!doctype html><html><head><style>
  /* @import "../../src/theme.css"; color: red */
  body { color: #333; background: white; padding: 12px; --line: rgb(200 200 200); --soft: hsl(0 0% 40%) }
  .step { background: url(#pattern); border: 1px solid #999 }
</style></head><body><p style="margin: 8px">Imported from "src/kit".</p><a href="#second">Next</a><a href="https://example.org/src/kit/x">Source</a>
<!-- <link rel="stylesheet" href="/src/theme.css"> --><a href="/orders">The page of today</a><p>Pick a color: red or green.</p>
<script>const step = 1</script></body></html>`

test('a page that stands alone has no findings, in or out of the source folder', () => {
  assert.deepEqual(lint({ 'prototypes/booking/index.html': GREY, 'prototypes/booking/look.css': 'p { color: #333 }' }), [])
  const inside = { 'src/prototype/booking/look.css': 'p { color: #333; margin: 8px }', 'src/prototype/booking/A.tsx': 'export const A = () => <button style={{ color: "red" }}>Go</button>\n' }
  assert.deepEqual(lint(inside, SETTINGS), [])
})

test('a prototype takes nothing of the application, whatever way it points to it', () => {
  const uses = {
    'link.html': '<link rel="stylesheet" href="../../src/theme.css">',
    'root.html': '\n<script type="module" src="/src/kit/Button/Button.tsx"></script>',
    'inline.html': '<script type="module">\nimport { Button } from "../../src/kit/Button/Button"\n</script>',
    'look.css': '@import "../../src/tokens/tokens.css";',
    'image.css': 'p { background: url("../../src/logo.svg?raw") }',
    'tokens.html': '<link rel="stylesheet" href="../../tokens/tokens.css">',
    'public.html': '<img src="../../public/logo.svg">',
    'alias.js': 'import { Button } from "@/kit/Button/Button"\n',
  }
  const files = Object.fromEntries(Object.entries(uses).map(([name, text]) => [`prototypes/booking/${name}`, text]))
  assert.deepEqual(lint(files, { ...APART, import_aliases: { '@/': 'src/' } }).sort(), [
    'UI-C5 prototypes/booking/alias.js:1',
    'UI-C5 prototypes/booking/image.css:1',
    'UI-C5 prototypes/booking/inline.html:2',
    'UI-C5 prototypes/booking/link.html:1',
    'UI-C5 prototypes/booking/look.css:1',
    'UI-C5 prototypes/booking/public.html:1',
    'UI-C5 prototypes/booking/root.html:2',
    'UI-C5 prototypes/booking/tokens.html:1',
  ])
})

test('one prototype may be made of several files, and use its own', () => {
  const files = { 'src/prototype/booking/index.html': '<script src="flow.js"></script><script src="./more/flow.js"></script>', 'src/prototype/booking/flow.js': "import './more/flow.js'\n" }
  assert.deepEqual(lint(files, SETTINGS), [])
})

test('the application takes nothing from a prototype, whatever file points to it', () => {
  const files = {
    'src/App.tsx': "import { flow } from '../prototypes/booking/flow'\n",
    'src/index.css': '@import "../prototypes/booking/look.css";',
    'index.html': '<script type="module" src="/prototypes/booking/flow.js"></script>',
    'tests/e2e/booking.spec.ts': "import '../../prototypes/booking/flow'\n",
  }
  const expected = ['UI-C5 index.html:1', 'UI-C5 src/App.tsx:1', 'UI-C5 src/index.css:1', 'UI-C5 tests/e2e/booking.spec.ts:1']
  for (const dir of ['prototypes', 'prototypes/', './prototypes']) assert.deepEqual(lint(files, { ...APART, prototype_dir: dir }).sort(), expected, dir)
})

test('a prototype is grey', () => {
  const colors = ['color: #2f6b3a', 'background: #ddd5c3', 'border: 1px solid red', '--brand: rgb(47, 107, 58)', 'color: hsl(130 40% 30%)', 'color: #0a0']
  for (const css of colors) {
    assert.deepEqual(lint({ 'prototypes/a/look.css': `p { ${css} }` }), ['UI-C7 prototypes/a/look.css:1'], css)
    assert.deepEqual(lint({ 'prototypes/a/index.html': `<p>\n<b style="${css}">red</b>` }), ['UI-C7 prototypes/a/index.html:2'], css)
  }
  assert.deepEqual(lint({ 'prototypes/a/index.html': '<svg><path fill="#a63d2f"/><path stroke="green" fill="none"/></svg>' }).length, 2)
  for (const css of ['color: #222', 'color: #f5f5f7', 'color: DimGray', 'color: rgb(20 20 20 / 50%)', 'color: var(--red)']) {
    assert.deepEqual(lint({ 'prototypes/a/look.css': `p { ${css} }` }), [], css)
  }
})

test('a prototype folder that holds the application is refused', () => {
  for (const dir of ['src', '.', '']) assert.throws(() => lintContext({ ...APART, prototype_dir: dir }), NotRunError, dir)
})

test('a long run of spaces after "import" does not slow the check down', () => {
  const started = Date.now()
  lint({ 'src/App.tsx': `import${' '.repeat(100000)}x`, 'prototypes/a/index.html': `import${' '.repeat(100000)}x` })
  assert.ok(Date.now() - started < 2000)
})

test('only the files asked for are read', () => {
  const files = { 'prototypes/a/index.html': '<link href="/src/theme.css">', 'prototypes/b/index.html': '<link href="/src/theme.css">' }
  assert.deepEqual(lint(files, APART, new Set(['prototypes/b/index.html'])), ['UI-C5 prototypes/b/index.html:1'])
})

test('comments of one language do not hide what another loads', () => {
  const app = "// covers src/*\nconst m = import.meta.glob('./pages/*.tsx')\nconst A = lazy(() => import('./prototype/a'))\n/** doc */\n"
  assert.deepEqual(lint({ 'src/App.tsx': app }, SETTINGS), ['UI-C5 src/App.tsx:3'])
  const page = '<input accept="image/*"><link rel="stylesheet" href="/src/t.css"><style>p{color:red} /* x */</style>'
  assert.deepEqual(lint({ 'prototypes/a/index.html': page }).sort(), ['UI-C5 prototypes/a/index.html:1', 'UI-C7 prototypes/a/index.html:1'])
})

test('aliases that start with # are followed, in imports only', () => {
  const settings = { ...SETTINGS, import_aliases: { '#/': 'src/', 'assets/': 'src/assets/' } }
  assert.deepEqual(lint({ 'src/App.tsx': "import { a } from '#/prototype/a'\n" }, settings), ['UI-C5 src/App.tsx:1'])
  assert.deepEqual(lint({ 'src/prototype/a/x.js': "import '#/kit/a'\n", 'src/prototype/a/index.html': '<img src="assets/x.png">' }, settings), ['UI-C5 src/prototype/a/x.js:1'])
})

test('a page with a large embedded font, and a folder named like a script, are read', () => {
  const font = `@font-face { src: url(data:font/woff2;base64,${'A'.repeat(400000)}) }`
  assert.deepEqual(lint({ 'prototypes/a/index.html': `<style>${font}\np { color: red }</style>`, 'three.js/readme.txt': 'x' }), ['UI-C7 prototypes/a/index.html:2'])
})

test('what loads nothing and what is no color has no finding', () => {
  const page = [
    '<script>next.onclick = () => { location.href = "/orders" }; const color = "red"; el.style = "color: red"</script>',
    '<a onclick="go(() => 1)" href="/orders">Today</a><option data-color="red">',
    '<svg><rect fill="url(#fade)"/><use href="#bed"/></svg>',
    '<style>a:hover #bed { margin: 0 } .x:not(#add) { fill: url(#fade) } p { color: ghostwhite; background: hsl(0 100% 100%) url(img/red.png) }</style>',
  ].join('\n')
  assert.deepEqual(lint({ 'prototypes/a/index.html': page }), [])
  assert.deepEqual(lint({ 'src/App.tsx': 'export const A = () => <Link href="/prototypes/a/index.html">Try</Link>\n' }), [])
})

test('attributes without quotes, capitals and minified styles are read', () => {
  for (const text of ['<link rel=stylesheet href=/src/theme.css>', '<script src=/src/x.js></script>', '<LINK HREF="/src/theme.css">', '<style>@import"../../src/theme.css";</style>']) {
    assert.deepEqual(lint({ 'prototypes/a/index.html': text }), ['UI-C5 prototypes/a/index.html:1'], text)
  }
  const colors = ['oklch(0.6 0.2 30)', 'lch(50% 60 30)', 'hwb(0 0% 0%)', 'rgb(100% 0% 0%)', 'rgb(200.5 0 0)', 'hsl(0.5turn 80% 40%)', 'hsl(-20 80% 40%)']
  for (const color of colors) assert.deepEqual(lint({ 'prototypes/a/a.css': `p{color:${color}}` }), ['UI-C7 prototypes/a/a.css:1'], color)
  assert.deepEqual(lint({ 'prototypes/a/a.css': 'p{border:1px solid#f00}', 'prototypes/a/b.html': '<font color=red>' }).length, 2)
})

test('elements in code and aliases in styles are followed', () => {
  const settings = { ...SETTINGS, import_aliases: { '@/': 'src/' } }
  assert.deepEqual(lint({
    'src/App.tsx': 'export const A = () => <iframe title="t" src="/src/prototype/a/index.html"/>\nexport const n: Array<string> = a < b ? [] : []\n',
    'src/index.css': '@import "@/prototype/look.css";',
    'src/prototype/a/A.tsx': 'export const A = () => <img alt="" src="/src/logo.svg"/>\n',
    'src/prototype/a/look.css': '@import "@/theme.css";',
  }, settings).filter((f) => f.startsWith('UI-C5')).sort(), ['UI-C5 src/App.tsx:1', 'UI-C5 src/index.css:1', 'UI-C5 src/prototype/a/A.tsx:1', 'UI-C5 src/prototype/a/look.css:1'])
})

test('text that looks like an attribute, entities and links between pages are left alone', () => {
  const page = `<p>Write color=red in the box</p><p style="font-family: &#039;Arial&#039;">x</p><link rel="canonical" href="/orders"><p style="color: honeydew">`
  assert.deepEqual(lint({ 'prototypes/a/index.html': page }), [])
  assert.deepEqual(lint({ 'prototypes/a/a.css': ':root { --_brand: #f00; --1: #0f0 }' }).length, 2)
  assert.deepEqual(lint({ 'prototypes/a/index.html': '<b style=color:red>x</b>\n<track src="/src/a.vtt">' }), ['UI-C5 prototypes/a/index.html:2', 'UI-C7 prototypes/a/index.html:1'])
})

test('findings below a style block keep their line', () => {
  const page = '<style>\np { margin: 0 }\n</style>\n<script>\nconst a = 1\n</script>\n<b style="color: red">x</b>\n<script src="/src/x.js"></script>'
  assert.deepEqual(lint({ 'prototypes/a/index.html': page }).sort(), ['UI-C5 prototypes/a/index.html:8', 'UI-C7 prototypes/a/index.html:7'])
})

test('scanned folders written in other ways are read as before, and once', () => {
  const files = { 'src/App.tsx': '// eslint-disable\n', 'v.config.ts': "import './prototypes/a/x'\n" }
  for (const dir of ['', '.']) assert.equal(lint(files, { ...APART, scan_dirs: [dir] }).length, 2, `"${dir}"`)
  const dotted = { ...SETTINGS, scan_dirs: ['./src'], source_dir: './src', prototype_dir: './src/prototype', kit_elements: ['button'] }
  assert.deepEqual(lint({ 'src/prototype/a.tsx': 'export const A = () => <button>Go</button>\n' }, dotted), [])
})
