#!/usr/bin/env node
// Checks of the frontend flow, run from the project root. Exit status: 0 passed, 1 failed, 3 not run, 2 usage.
import { spawnSync } from 'node:child_process'
import { appendFileSync, existsSync, rmSync } from 'node:fs'
import path from 'node:path'
import { apiTypesFindings } from './lib/api-types.mjs'
import { checkFeatures, checkKit, checkProposals, FREEZABLE } from './lib/coverage.mjs'
import { guardChange, toProjectPaths } from './lib/diff-guard.mjs'
import { changedFiles, projectPrefix, refExists } from './lib/git.mjs'
import { checkErrorCodes } from './lib/error-codes.mjs'
import { lintContext, lintProject, LINT_RULES } from './lib/lint.mjs'
import { combine, EXIT, FAIL, NOT_RUN, NotRunError, outcomeOfExit, PASS, USAGE_ERROR } from './lib/outcome.mjs'
import { loadSettings, setting } from './lib/project.mjs'
import { applyBaseline, countViolations, keepRules, readBaseline, writeBaseline } from './lib/ratchet.mjs'
import { printCheck } from './lib/report.mjs'
import { convertTailoring, inspectTailoring } from './lib/tailoring.mjs'
import { checkToolchain } from './lib/toolchain.mjs'
import { branchContext, CHANGED, expandWhen, levelDepth, partCommand, partsAtStep, projectStep, selectParts, STEPS } from './lib/selection.mjs'
import { checkReferences } from './lib/references.mjs'
import { startRun } from './lib/trace.mjs'
import { semanticTokens } from './lib/token-list.mjs'
import { compareReferences, existingReferences, visualContext, visualStories } from './lib/visual.mjs'

const USAGE = `usage: ui-check.mjs <command> [options]
  ui-lint [--update-baseline] [files...]
                               style and boundary rules, inline disables, against the frozen baseline;
                               with files, only those files; the baseline also freezes the
                               components, screens and error codes nothing is
                               written about
  api-types                    types of the API equal to those its contract generates
  references                   code references of the patterns: the file exists, the commit is in the history of the base
  token-list                   prints the semantic tokens, the only ones a style may use
  coverage                     step 1: new kit components have an approved proposal; from step 2: contracts
                               and state matrices covered by stories with assertions,
                               every error code of the API with a state
  diff [--base <ref>]          path of the feature and files a feature change may not touch
  toolchain                    supported Storybook version and its official skills
  tailoring [--convert]        form of the tailoring files; --convert rewrites an earlier form
  visual [--update]            visual regression of kit stories and key pages (CI only)
  level <name> [--changed|--full] [--base <ref>]
                               runs the parts of a level and gives one outcome; --changed runs only what
                               the change reaches, --full every part; by default the branch decides`

const root = process.cwd()
const trace = startRun({ skill: 'ui-check', script: 'skills/ui-check/scripts/ui-check.mjs' })
const traceFields = {}
const outcomeOf = (findings) => (findings.length > 0 ? FAIL : PASS)

function optionValue(args, name) {
  const i = args.indexOf(name)
  return i >= 0 ? args[i + 1] : undefined
}

function baseOf(settings, args) {
  return optionValue(args, '--base') ?? process.env.UI_CHECK_BASE ?? setting(settings, 'base_ref')
}

function uiLint(settings, args) {
  const only = args.filter((a) => !a.startsWith('--'))
  const scope = only.length ? new Set(only) : null
  if (scope && args.includes('--update-baseline')) {
    console.error('The baseline is rewritten only from a scan of the whole project: run --update-baseline without files.')
    return USAGE_ERROR
  }
  const violations = lintProject(root, lintContext(settings), scope)
  const baselineRel = setting(settings, 'violations_baseline')
  if (args.includes('--update-baseline')) {
    const { absent, unread, notes } = freezableCoverage(settings)
    violations.push(...absent)
    const frozen = unread.length && existsSync(path.join(root, baselineRel)) ? readBaseline(root, baselineRel) : {}
    writeBaseline(root, baselineRel, keepRules(countViolations(violations), frozen, unread))
    return printCheck('ui-lint', {
      outcome: PASS,
      notes: [`baseline ${baselineRel} rewritten with ${violations.length} violations: commit it in a change of its own`, ...notes],
    })
  }
  const { grown, shrunk } = applyBaseline(violations, readBaseline(root, baselineRel), scope, LINT_RULES)
  const notes = [`${violations.length} violations, ${violations.length - grown.length} frozen in ${baselineRel}`]
  if (scope) notes.unshift(`files given: ${scope.size}; the others are not scanned`)
  if (shrunk.length) notes.push(`fewer violations than frozen, the baseline can be lowered: ${shrunk.join('; ')}`)
  return printCheck('ui-lint', { outcome: outcomeOf(grown), findings: grown, notes })
}

/** Step 1 asks new kit components for a proposal; from step 2 contracts, matrices and stories count. */
function coverageFindings(settings) {
  if (projectStep(settings) < 2) return { all: checkProposals(root, settings), notes: [] }
  const written = [...checkKit(root, settings), ...checkFeatures(root, settings)]
  try {
    const codes = checkErrorCodes(root, settings)
    return { all: [...written, ...codes.findings], notes: codes.notes }
  } catch (error) {
    if (!(error instanceof NotRunError)) throw error
    return { all: written, notes: [], notRun: error.message }
  }
}

/** What the baseline can freeze of the coverage. A project that runs only the lint may lack its settings. */
function freezableCoverage(settings) {
  try {
    const { all, notRun } = coverageFindings(settings)
    return { absent: all.filter((f) => f.absent), unread: notRun ? ['UI-C8'] : [], notes: notRun ? [`error codes not read, their frozen counts are kept: ${notRun}`] : [] }
  } catch (error) {
    if (!(error instanceof NotRunError)) throw error
    return { absent: [], unread: [...FREEZABLE], notes: [`components and screens not read, their frozen counts are kept: ${error.message}`] }
  }
}

function coverage(settings) {
  const { all, notes, notRun } = coverageFindings(settings)
  const baselineRel = settings.violations_baseline
  const baseline = baselineRel && existsSync(path.join(root, baselineRel)) ? readBaseline(root, baselineRel) : {}
  const missing = all.filter((f) => f.absent)
  const { grown, shrunk } = applyBaseline(missing, baseline, null, FREEZABLE)
  const findings = [...all.filter((f) => !f.absent), ...grown]
  if (missing.length > grown.length) notes.push(`${missing.length - grown.length} components, screens or error codes older than the setup, with nothing written about them, frozen in ${baselineRel}`)
  if (shrunk.length) notes.push(`fewer than frozen, the baseline can be lowered: ${shrunk.join('; ')}`)
  if (notRun && findings.length > 0) notes.push(`error codes not compared: ${notRun}`)
  const outcome = notRun && findings.length === 0 ? NOT_RUN : outcomeOf(findings)
  return printCheck('coverage', { outcome, findings, notes, reason: outcome === NOT_RUN ? notRun : '' })
}

function apiTypes(settings) {
  const { findings, notes } = apiTypesFindings(root, settings)
  return printCheck('api-types', { outcome: outcomeOf(findings), findings, notes })
}

/** `base_ref`, or its remote branch where only that exists, as in a CI checkout. */
function integrationRef(settings) {
  const ref = setting(settings, 'base_ref')
  return [ref, `origin/${ref}`, process.env.UI_CHECK_BASE].find((r) => r && refExists(root, r)) ?? ref
}

/** The branch of `base_ref`, not the one a change goes into: before a promotion that one lacks the commit. */
function references(settings, args) {
  const { findings, notes } = checkReferences(root, settings, optionValue(args, '--base') ?? integrationRef(settings))
  return printCheck('references', { outcome: outcomeOf(findings), findings, notes })
}

function tokenList(settings) {
  process.stdout.write(`${semanticTokens(root, settings).join('\n')}\n`)
  return EXIT[PASS]
}

function diff(settings, args) {
  const base = baseOf(settings, args)
  const files = toProjectPaths(changedFiles(root, base), projectPrefix(root))
  const { features, path: actual, findings } = guardChange(root, settings, files)
  const notes = [`${files.length} files changed against ${base}`]
  notes.push(features.length ? `features: ${features.join(', ')}; path from the diff: ${actual}` : 'no feature changed')
  return printCheck('diff', { outcome: outcomeOf(findings), findings, notes })
}

function toolchain(settings) {
  const { findings, notes } = checkToolchain(root, settings)
  return printCheck('toolchain', { outcome: outcomeOf(findings), findings, notes })
}

function tailoring(args) {
  if (args.includes('--convert')) {
    const converted = convertTailoring(root)
    const notes = converted.length ? converted.map((rel) => `${rel} converted: its settings are now its front matter`) : ['no file in an earlier form']
    return printCheck('tailoring', { outcome: PASS, notes })
  }
  const findings = inspectTailoring(root)
  return printCheck('tailoring', { outcome: outcomeOf(findings), findings })
}

function runCommand(command, env = {}) {
  const result = spawnSync(command, { cwd: root, shell: true, stdio: 'inherit', env: { ...process.env, ...env } })
  if (result.error) throw new NotRunError(`cannot start "${command}": ${result.error.message}`)
  return result.status ?? 1
}

function visual(settings, args) {
  const ctx = visualContext(settings)
  const command = setting(settings, 'visual_command')
  const stories = visualStories(root, ctx)
  if (args.includes('--update')) {
    if (process.env.CI !== 'true' || process.env.UI_VISUAL_REFERENCES !== 'write') {
      console.error('Visual references are written only by the CI references workflow, never in a feature branch.')
      return USAGE_ERROR
    }
    const { orphans } = compareReferences(stories, existingReferences(root, ctx))
    for (const orphan of orphans) rmSync(path.join(root, ctx.visualDir, orphan))
    const status = runCommand(`${command} --update-snapshots=changed`)
    return printCheck('visual', { outcome: outcomeOfExit(status), notes: [`${stories.length} stories rendered: missing and changed references written, ${orphans.length} removed`] })
  }
  if (process.env.CI !== 'true') {
    return printCheck('visual', { outcome: NOT_RUN, reason: 'runs only in CI, where the references are rendered' })
  }
  const { missing, orphans } = compareReferences(stories, existingReferences(root, ctx))
  const status = runCommand(command)
  const notes = [`${stories.length - missing.length} of ${stories.length} stories compared`]
  if (orphans.length) notes.push(`references without a story, ignored: ${orphans.join(', ')}`)
  if (missing.length) notes.push(`stories without a reference: ${missing.map((s) => s.id).join(', ')}`)
  let outcome = outcomeOfExit(status)
  if (outcome === PASS && missing.length) outcome = NOT_RUN
  const reason = outcome === NOT_RUN ? 'new stories need references from the references workflow' : ''
  return printCheck('visual', { outcome, notes, reason })
}

const SKIPPED = 'skipped'
const LATER = 'later'

function writeSummary(name, rows, overall, notes) {
  const label = { [PASS]: 'passed', [FAIL]: 'failed', [NOT_RUN]: 'not run', [SKIPPED]: 'skipped' }
  const lines = [`## Level ${name}: ${label[overall]}`, '', ...notes.map((n) => `- ${n}`), ...(notes.length ? [''] : [])]
  lines.push('| Part | Outcome | Seconds |', '|---|---|---|')
  for (const r of rows) lines.push(`| ${r.part} | ${r.outcome === LATER ? `not installed (step ${r.step})` : label[r.outcome]} | ${r.seconds} |`)
  const text = lines.join('\n')
  process.stdout.write(`\n${text}\n`)
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${text}\n`)
}

/** Files the change touches, as project paths; null when the diff cannot be computed. */
function changeOf(base) {
  try {
    return toProjectPaths(changedFiles(root, base), projectPrefix(root))
  } catch (error) {
    if (error instanceof NotRunError) return null
    throw error
  }
}

/** Parts to run and their commands; parts left out are skipped, with the reason in the notes. */
function planLevel(settings, name, parts, args) {
  const force = args.includes('--changed') ? CHANGED : args.includes('--full') ? 'full' : null
  const { depth, reason } = levelDepth(settings, name, { ...branchContext(root), force })
  const notes = [`depth: ${depth} (${reason})`]
  if (depth !== CHANGED) return { notes, commands: new Map(parts.map((p) => [p.part, p.run])) }
  const base = baseOf(settings, args)
  const otherWhen = expandWhen(Object.values(settings.levels).flat(), settings).map((p) => p?.when ?? [])
  const { full, selected } = selectParts(parts, changeOf(base), { unchecked: settings.unchecked_paths ?? [], otherWhen })
  if (full) notes.push(full)
  const exists = (rel) => existsSync(path.join(root, rel))
  const commands = new Map([...selected].map(([part, files]) => {
    const p = parts.find((x) => x.part === part)
    return [part, partCommand(p, files, base, exists)]
  }))
  if (commands.size < parts.length) {
    const where = (settings.changed_levels ?? []).includes(name) && settings.integration_branch
      ? `on ${settings.integration_branch}`
      : 'in CI, where this level runs in full'
    notes.push(`skipped parts are not reached by the change against ${base}; they run ${where}`)
  }
  return { notes, commands }
}

function level(settings, args) {
  const name = args[0]
  const declared = setting(settings, 'levels')[name]
  if (!Array.isArray(declared) || declared.length === 0) throw new NotRunError(`level "${name}" has no parts in the tailoring`)
  const step = projectStep(settings)
  const { installed: parts, later } = partsAtStep(expandWhen(declared, settings), step)
  const laterRows = later.map((p) => ({ part: p.part, step: p.step, outcome: LATER, ms: 0, seconds: '0.0' }))
  const stepNote = `step ${step} of 3: ${STEPS[step]}`
  if (parts.length === 0) {
    writeSummary(name, laterRows, NOT_RUN, [stepNote, `the ${name} level starts at step ${Math.min(...later.map((p) => p.step))}`])
    return EXIT[NOT_RUN]
  }
  const ciOnly = (settings.ci_only_levels ?? []).includes(name)
  const { notes, commands } = ciOnly && process.env.CI !== 'true'
    ? { notes: ['runs only in CI'], commands: new Map(parts.map((p) => [p.part, null])) }
    : planLevel(settings, name, parts, args.slice(1))
  const rows = []
  for (const { part } of parts) {
    const started = Date.now()
    let outcome = SKIPPED
    if (commands.has(part)) outcome = commands.get(part) === null ? NOT_RUN : outcomeOfExit(runCommand(commands.get(part)))
    const ms = Date.now() - started
    rows.push({ part, outcome, ms, seconds: (ms / 1000).toFixed(1) })
  }
  const ran = rows.filter((r) => r.outcome !== SKIPPED)
  const overall = combine(ran.map((r) => r.outcome))
  traceFields.phases = rows.map((r) => ({ name: r.part, duration_ms: r.ms, ...(r.outcome === SKIPPED ? {} : { outcome: traceOutcomeOf[r.outcome] }) }))
  writeSummary(name, [...rows, ...laterRows], overall, [stepNote, ...notes])
  const budget = settings.level_budget_seconds?.[name]
  const total = rows.reduce((sum, r) => sum + Number(r.seconds), 0)
  if (budget && total > budget) console.warn(`Level ${name} took ${total.toFixed(0)} s, over its budget of ${budget} s.`)
  return EXIT[overall]
}

const traceOutcomeOf = { [PASS]: 'ok', [FAIL]: 'failed', [NOT_RUN]: 'not_run' }
const COMMANDS = { 'ui-lint': uiLint, 'api-types': apiTypes, 'token-list': tokenList, references, coverage, diff, toolchain, visual, level }
const WITHOUT_SETTINGS = { tailoring }

function main(argv) {
  const [command, ...args] = argv
  const run = COMMANDS[command]
  const runAlone = WITHOUT_SETTINGS[command]
  if (!run && !runAlone) {
    console.error(USAGE)
    return USAGE_ERROR
  }
  traceFields.command = command
  try {
    return runAlone ? runAlone(args) : run(loadSettings(root), args)
  } catch (error) {
    if (!(error instanceof NotRunError)) console.error(error.stack)
    return printCheck(command, { outcome: NOT_RUN, reason: error.message })
  }
}

const status = main(process.argv.slice(2))
process.exitCode = status
trace.end(status, traceFields)
