// The boundaries of the kit change with its type, and aliases of the project are followed.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lintContext, lintProject } from '../lib/lint.mjs'
import { NotRunError } from '../lib/outcome.mjs'
import { loadSettings } from '../lib/project.mjs'
import { project, SETTINGS } from './helpers.mjs'

const FILES = {
  'src/kit/Button/Button.tsx': "import { Button as Base } from '@acme/ui/button'\n",
  'src/features/orders/Orders.tsx': "import { Table } from '@acme/ui'\nimport { x } from '@acme/ui-icons'\n",
}
const lint = (settings, files = FILES) => {
  const root = project(files, { ...SETTINGS, ...settings })
  return lintProject(root, lintContext(loadSettings(root))).map((f) => `${f.rule} ${f.where}`)
}

test('with an adopted library only the kit imports it', () => {
  assert.deepEqual(lint({ kit_type: 'adopted-library', kit_packages: ['@acme/ui'] }), ['UI-K7 src/features/orders/Orders.tsx:1'])
})

test('with a kit of its own the packages under it stay in the kit too, and may be none', () => {
  assert.deepEqual(lint({ kit_type: 'own-kit', kit_packages: ['@acme/ui'] }), ['UI-K7 src/features/orders/Orders.tsx:1'])
  assert.deepEqual(lint({ kit_type: 'own-kit' }), [])
})

test('an adopted library with no package named, or an unknown type, is not run', () => {
  assert.throws(() => lint({ kit_type: 'adopted-library' }), NotRunError)
  assert.throws(() => lint({ kit_type: 'mixed' }), NotRunError)
})

test('import aliases of the project are followed', () => {
  const files = { 'src/features/orders/Orders.tsx': "import { client } from '@/data/client'\n" }
  assert.deepEqual(lint({}, files), [])
  assert.deepEqual(lint({ import_aliases: { '@/': 'src/' } }, files), ['UI-C4 src/features/orders/Orders.tsx:1'])
})

test('a native element the kit has a component for is a violation outside the kit, stories apart', () => {
  const files = {
    'src/kit/Button/Button.tsx': 'export const Button = () => <button />\n',
    'src/features/orders/Orders.tsx': 'export const Orders = () => (\n  <button\n    type="button">x</button>)\nconst a = <buttons />\nconst b = <table />\n',
    'src/features/orders/Orders.stories.tsx': 'const a = <button />\n',
  }
  assert.deepEqual(lint({ kit_elements: ['button', 'input'] }, files), ['UI-K8 src/features/orders/Orders.tsx:2'])
  assert.deepEqual(lint({}, files), [])
})

test('the class names of an existing kit may have several prefixes', () => {
  const files = { 'src/features/orders/Orders.css': '.orders .btn { margin: 0; }\n.orders .action-danger { margin: 0; }\n.orders .xbtn { margin: 0; }\n' }
  assert.deepEqual(lint({ kit_class_prefix: ['btn', 'action'] }, files), ['UI-K6 src/features/orders/Orders.css:1', 'UI-K6 src/features/orders/Orders.css:2'])
})
