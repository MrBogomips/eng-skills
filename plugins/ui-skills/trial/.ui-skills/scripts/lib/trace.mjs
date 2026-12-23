// Execution traces: one JSON line per run, appended to <plugin>.jsonl in the folder named by HARNESS_TRACE_DIR.
// Without the variable nothing is written. A trace that cannot be written is dropped: the run is unchanged.
import { appendFileSync, mkdirSync } from 'node:fs'
import path from 'node:path'

/** The plugin as its manifest names it. The scripts run from a copy in the project, away from the manifest. */
export const PLUGIN = { name: 'ui-skills', version: '0.2.1' }

const VARIABLE = 'HARNESS_TRACE_DIR'

/** Trace outcome of an exit status: 0 ok, 1 failed, anything else (3 not run, 2 usage) not run. */
export function traceOutcome(status) {
  if (status === 0) return 'ok'
  if (status === 1) return 'failed'
  return 'not_run'
}

/** The folder for the traces; null when the variable is unset or not an absolute path. */
export function traceFolder(env = process.env) {
  const dir = env[VARIABLE]
  return dir && path.isAbsolute(dir) ? dir : null
}

/** Appends one event; returns whether it was written. Never throws. */
export function writeTrace(event, env = process.env) {
  const dir = traceFolder(env)
  if (!dir) return false
  try {
    mkdirSync(dir, { recursive: true })
    appendFileSync(path.join(dir, `${PLUGIN.name}.jsonl`), `${JSON.stringify(event)}\n`)
    return true
  } catch {
    return false
  }
}

/** Starts timing a run of a script; `end` writes its event with the exit status and optional extra fields. */
export function startRun({ skill, script }) {
  const started = new Date()
  const clock = performance.now()
  return {
    end(status, extra = {}) {
      writeTrace({
        plugin: PLUGIN.name,
        version: PLUGIN.version,
        skill,
        script,
        start: started.toISOString(),
        duration_ms: Math.round(performance.now() - clock),
        outcome: traceOutcome(status),
        ...extra,
      })
    },
  }
}
