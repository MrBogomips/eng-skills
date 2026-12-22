// Report of an executable check: a findings table for people, then the block a script reads.
import { severityOf } from './rules.mjs'
import { EXIT, FAIL, NOT_RUN, PASS } from './outcome.mjs'

/** A finding of a check, as the C5 findings block expects it. */
export function finding(rule, where, message) {
  return { rule, where, message, severity: severityOf(rule) }
}

function yamlString(value) {
  return JSON.stringify(String(value))
}

export function findingsBlock(findings, notRun = []) {
  const verdict = { high: 0, medium: 0, low: 0 }
  for (const f of findings) verdict[f.severity] += 1
  const lines = ['```yaml', 'findings:']
  if (findings.length === 0) lines[1] = 'findings: []'
  findings.forEach((f, i) => {
    lines.push(
      `  - {n: ${i + 1}, source: check, severity: ${f.severity}, rule: ${f.rule}, ` +
        `where: ${yamlString(f.where)}, waived_by: null}`,
    )
  })
  lines.push(`verdict: {high: ${verdict.high}, medium: ${verdict.medium}, low: ${verdict.low}}`)
  lines.push(`not_run: [${notRun.map(yamlString).join(', ')}]`)
  lines.push('```')
  return lines.join('\n')
}

export function findingsTable(findings) {
  if (findings.length === 0) return ''
  const rows = findings.map(
    (f, i) => `| ${i + 1} | ${f.severity} | ${f.rule} | \`${f.where}\` | ${f.message.replace(/\|/g, '\\|')} |`,
  )
  return ['| # | Severity | Rule | Where | Finding |', '|---|---|---|---|---|', ...rows].join('\n')
}

/** Prints the report of one check and returns its exit status. */
export function printCheck(name, { outcome, findings = [], notes = [], reason = '' }) {
  const label = { [PASS]: 'passed', [FAIL]: 'failed', [NOT_RUN]: 'not run' }[outcome]
  const out = [`## ${name}: ${label}${reason ? ` (${reason})` : ''}`]
  for (const note of notes) out.push(`- ${note}`)
  const table = findingsTable(findings)
  if (table) out.push('', table)
  out.push('', findingsBlock(findings, outcome === NOT_RUN ? [name] : []))
  const stream = outcome === PASS ? process.stdout : process.stderr
  stream.write(`${out.join('\n')}\n`)
  return EXIT[outcome]
}

export { FAIL, NOT_RUN, PASS }
