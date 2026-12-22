#!/usr/bin/env node
// Token checks, run from the project root:
// 1. lint the tokens once per context of every modifier (the linter only reads
//    the default context of a resolver document);
// 2. rebuild the outputs and fail when they differ from the committed files.
// Exit status: 0 passed, 1 failed, 3 not run.
import { execFileSync, spawnSync } from 'node:child_process'
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { EXIT, NOT_RUN, NotRunError } from './lib/outcome.mjs'
import { loadSettings, setting } from './lib/project.mjs'
import { startRun } from './lib/trace.mjs'

const root = process.cwd()
const trace = startRun({ skill: 'ui-tokens', script: 'skills/ui-check/scripts/check-tokens.mjs' })
// Every way out of the script ends in process.exit: the event is written once, with the final status.
process.on('exit', (code) => trace.end(code))
let tokensDir, resolverFile, outputDir
try {
  const settings = loadSettings(root)
  const resolver = path.join(root, setting(settings, 'tokens_resolver'))
  tokensDir = path.dirname(resolver)
  resolverFile = path.basename(resolver)
  outputDir = path.join(root, setting(settings, 'tokens_out'))
} catch (error) {
  if (!(error instanceof NotRunError)) throw error
  console.error(`tokens: not run (${error.message})`)
  process.exit(EXIT[NOT_RUN])
}

// The CLI entry file, started with the current Node.js binary so that the
// script does not depend on the shell or on the platform's executable shims.
function terrazzoCli() {
  const require = createRequire(path.join(root, 'package.json'))
  let manifestPath
  try {
    manifestPath = require.resolve('@terrazzo/cli/package.json')
  } catch {
    console.error('tokens: not run (@terrazzo/cli is not installed in the project)')
    process.exit(EXIT[NOT_RUN])
  }
  const manifest = JSON.parse(readFileSync(manifestPath, 'utf8'))
  return path.join(path.dirname(manifestPath), manifest.bin.tz)
}

const cli = terrazzoCli()

function tz(args) {
  const result = spawnSync(process.execPath, [cli, ...args], { cwd: root, stdio: 'inherit' })
  if (result.error) throw result.error
  return result.status === 0
}

function lintEveryContext() {
  const resolver = JSON.parse(readFileSync(path.join(tokensDir, resolverFile), 'utf8'))
  const modifiers = Object.entries(resolver.modifiers ?? {})
  if (modifiers.length === 0) return tz(['check'])

  const workDir = mkdtempSync(path.join(tmpdir(), 'tokens-check-'))
  let passed = true
  try {
    cpSync(tokensDir, workDir, { recursive: true })
    const variantFile = path.join(workDir, resolverFile)
    for (const [modifier, definition] of modifiers) {
      for (const context of Object.keys(definition.contexts)) {
        const variant = {
          ...resolver,
          modifiers: { ...resolver.modifiers, [modifier]: { ...definition, default: context } },
        }
        writeFileSync(variantFile, JSON.stringify(variant, null, 2))
        console.log(`Linting tokens with ${modifier}=${context}`)
        if (!tz(['check', variantFile])) passed = false
      }
    }
  } finally {
    rmSync(workDir, { recursive: true, force: true })
  }
  return passed
}

function outputsAreCurrent() {
  if (!tz(['build'])) return false
  // Compares the working tree with the index, so staged outputs count as committed.
  const git = (args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim()
  const changed = [
    git(['diff', '--name-only', '--', outputDir]),
    git(['ls-files', '--others', '--exclude-standard', '--', outputDir]),
  ]
    .filter(Boolean)
    .join('\n')
  if (changed === '') return true
  console.error(
    `Generated token files differ from the committed ones:\n${changed}\n` +
      `They are build outputs: change the token source in ${path.relative(root, tokensDir)}/ and rebuild them.`,
  )
  return false
}

const lintPassed = lintEveryContext()
const outputsCurrent = outputsAreCurrent()
process.exit(lintPassed && outputsCurrent ? 0 : 1)
