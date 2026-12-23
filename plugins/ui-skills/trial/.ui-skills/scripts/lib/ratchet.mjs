// Frozen violations: counts per file and rule that may shrink but never grow.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { NotRunError } from './outcome.mjs'

/** What a frozen count is for: the file, or the key of a finding that is one of several things in a file. */
const keyOf = (v) => v.key ?? v.where.replace(/:\d+$/, '')

export function countViolations(violations) {
  const counts = {}
  for (const v of violations) {
    const file = keyOf(v)
    counts[file] ??= {}
    counts[file][v.rule] = (counts[file][v.rule] ?? 0) + 1
  }
  return counts
}

/** The counts with those of `rules` taken from `frozen`: what could not be read is not gone. */
export function keepRules(counts, frozen, rules) {
  const out = { ...counts }
  for (const [file, byRule] of Object.entries(frozen)) {
    const kept = Object.fromEntries(Object.entries(byRule).filter(([rule]) => rules.includes(rule)))
    if (Object.keys(kept).length > 0) out[file] = { ...out[file], ...kept }
  }
  return out
}

export function readBaseline(root, rel) {
  const abs = path.join(root, rel)
  if (!existsSync(abs)) throw new NotRunError(`baseline ${rel} not found: create it with "ui-check.mjs ui-lint --update-baseline"`)
  try {
    const data = JSON.parse(readFileSync(abs, 'utf8'))
    if (data.version !== 1 || typeof data.counts !== 'object') throw new Error('expected {"version": 1, "counts": {}}')
    return data.counts
  } catch (error) {
    throw new NotRunError(`baseline ${rel} is not valid: ${error.message}`)
  }
}

export function writeBaseline(root, rel, counts) {
  const abs = path.join(root, rel)
  mkdirSync(path.dirname(abs), { recursive: true })
  const sorted = Object.fromEntries(Object.keys(counts).sort().map((f) => [f, counts[f]]))
  writeFileSync(abs, `${JSON.stringify({ version: 1, counts: sorted }, null, 2)}\n`)
}

/**
 * Applies the baseline. Every violation of a file and rule whose count grew is new: all of them are reported,
 * since lines move and the new one cannot be told from the frozen ones. With a `scope`, only the files in it were
 * scanned: the frozen counts of the other files are left alone. With `rules`, the frozen counts of the other rules
 * are: another check answers them.
 */
export function applyBaseline(violations, baseline, scope = null, rules = null) {
  const counts = countViolations(violations)
  const grown = []
  const shrunk = []
  for (const [file, byRule] of Object.entries(counts)) {
    for (const [rule, n] of Object.entries(byRule)) {
      const frozen = baseline[file]?.[rule] ?? 0
      if (n > frozen) grown.push(...violations.filter((v) => keyOf(v) === file && v.rule === rule))
    }
  }
  for (const [file, byRule] of Object.entries(baseline)) {
    if (scope && !scope.has(file)) continue
    for (const [rule, frozen] of Object.entries(byRule)) {
      if (rules && !rules.has(rule)) continue
      const n = counts[file]?.[rule] ?? 0
      if (n < frozen) shrunk.push(`${file} ${rule}: ${frozen} frozen, ${n} left`)
    }
  }
  return { grown, shrunk }
}
