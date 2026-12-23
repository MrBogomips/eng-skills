// A prototype stands apart: nothing of the application in it, nothing of it in the application, and none of the rules
// on style, which a grey throwaway page would only break.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lintContext, lintProject } from '../lib/lint.mjs'
import { project, SETTINGS } from './helpers.mjs'

const APART = { ...SETTINGS, prototype_dir: 'prototypes' }
const lint = (files, settings = APART, scope = null) => lintProject(project(files), lintContext(settings), scope).map((f) => `${f.rule} ${f.where}`)

const GREY = `<!doctype html><html><head><style>
  body { color: #333; background: white; padding: 12px }
  .step { background: url(#pattern); border: 1px solid #999 }
</style></head><body><p style="margin: 8px">Imported from "src/kit".</p><a href="#second">Next</a><a href="https://example.org/src/kit/x">Source</a>
<script>const step = { color: 'red' }</script></body></html>`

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
    'alias.js': 'import { Button } from "@/kit/Button/Button"\n',
  }
  const files = Object.fromEntries(Object.entries(uses).map(([name, text]) => [`prototypes/booking/${name}`, text]))
  assert.deepEqual(lint(files, { ...APART, import_aliases: { '@/': 'src/' } }).sort(), [
    'UI-C5 prototypes/booking/alias.js:1',
    'UI-C5 prototypes/booking/image.css:1',
    'UI-C5 prototypes/booking/inline.html:2',
    'UI-C5 prototypes/booking/link.html:1',
    'UI-C5 prototypes/booking/look.css:1',
    'UI-C5 prototypes/booking/root.html:2',
  ])
})

test('one prototype may be made of several files, and use its own', () => {
  const files = { 'src/prototype/booking/index.html': '<script src="flow.js"></script><script src="./more/flow.js"></script>', 'src/prototype/booking/flow.js': "import './more/flow.js'\n" }
  assert.deepEqual(lint(files, SETTINGS), [])
})

test('the application takes nothing from a prototype outside the source folder', () => {
  assert.deepEqual(lint({ 'src/App.tsx': "import { flow } from '../prototypes/booking/flow'\n" }), ['UI-C5 src/App.tsx:1'])
})

test('only the files asked for are read', () => {
  const files = { 'prototypes/a/index.html': '<link href="/src/theme.css">', 'prototypes/b/index.html': '<link href="/src/theme.css">' }
  assert.deepEqual(lint(files, APART, new Set(['prototypes/b/index.html'])), ['UI-C5 prototypes/b/index.html:1'])
})
