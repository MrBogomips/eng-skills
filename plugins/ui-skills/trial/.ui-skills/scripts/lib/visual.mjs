// The stories under visual regression: every kit story and the stories tagged as key pages.
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import path from 'node:path'
import { NotRunError } from './outcome.mjs'
import { isUnder, setting } from './project.mjs'

export function visualContext(settings) {
  return {
    kitDir: setting(settings, 'kit_dir'),
    tag: setting(settings, 'key_page_tag'),
    visualDir: setting(settings, 'visual_dir'),
    storybookDir: setting(settings, 'storybook_static_dir'),
  }
}

export function referenceName(storyId) {
  return `${storyId}.png`
}

/** Stories to compare, from the index of a built Storybook. */
export function visualStories(root, ctx) {
  const indexPath = path.join(root, ctx.storybookDir, 'index.json')
  if (!existsSync(indexPath)) throw new NotRunError(`${ctx.storybookDir}/index.json not found: build Storybook first`)
  const index = JSON.parse(readFileSync(indexPath, 'utf8'))
  return Object.values(index.entries ?? {})
    .filter((e) => e.type === 'story')
    .filter((e) => isUnder(e.importPath.replace(/^\.\//, ''), ctx.kitDir) || (e.tags ?? []).includes(ctx.tag))
    .map((e) => ({ id: e.id, title: e.title, name: e.name, reference: referenceName(e.id) }))
    .sort((a, b) => a.id.localeCompare(b.id))
}

export function existingReferences(root, ctx) {
  const dir = path.join(root, ctx.visualDir)
  return existsSync(dir) ? readdirSync(dir).filter((n) => n.endsWith('.png')).sort() : []
}

/** Stories without a reference, and references without a story. */
export function compareReferences(stories, references) {
  const expected = new Set(stories.map((s) => s.reference))
  const present = new Set(references)
  return {
    missing: stories.filter((s) => !present.has(s.reference)),
    orphans: references.filter((r) => !expected.has(r)),
  }
}
