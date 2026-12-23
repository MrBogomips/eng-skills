// The semantic tokens of the project, read from the compiled style sheets: what an agent may choose from.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { NotRunError } from './outcome.mjs'
import { listFiles, setting } from './project.mjs'

export function semanticTokens(root, settings) {
  const dir = setting(settings, 'tokens_out')
  const primitives = setting(settings, 'primitive_token_prefixes')
  const names = new Set()
  for (const rel of listFiles(root, dir).filter((f) => f.endsWith('.css'))) {
    const css = readFileSync(path.join(root, rel), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
    for (const m of css.matchAll(/(?<![\w-])--([\w-]+)\s*:/g)) names.add(m[1])
  }
  if (names.size === 0) throw new NotRunError(`no compiled token in ${dir}/: build the tokens first`)
  return [...names].filter((name) => !primitives.some((p) => name.startsWith(p))).sort().map((name) => `--${name}`)
}
