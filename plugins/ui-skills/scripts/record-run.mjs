#!/usr/bin/env node
// Execution trace of a skill's own run, when the harness names a folder for traces.
//
//   record-run.mjs start --skill <name>
//   record-run.mjs end   --skill <name> --started <time> --outcome <ok|failed|not_run> [--mode <word>]
//
// `start` prints the time the run began, for the skill to give back to `end`, which appends one event with names,
// times and the outcome only. Without a folder both print and write nothing. The exit status is always 0: a trace
// never changes the run it describes, and an event that cannot be written is dropped, with the reason on stderr.
import { existsSync } from 'node:fs'
import path from 'node:path'
import { PLUGIN, traceFolder, writeTrace } from '../skills/ui-check/scripts/lib/trace.mjs'

const WORD = /^[a-z0-9]+(-[a-z0-9]+)*$/
const STAMP = /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/
const OUTCOMES = ['ok', 'failed', 'not_run']

/** The event of a run that ends now, or the reason it must not be written. */
function eventOf({ skill = '', started = '', outcome = '', mode = '' }, now) {
  const isSkill = WORD.test(skill) && existsSync(path.join(import.meta.dirname, '..', 'skills', skill, 'SKILL.md'))
  if (!isSkill) return { reason: `"${skill}" is not a skill of this plugin` }
  if (!OUTCOMES.includes(outcome)) return { reason: `the outcome is one of ${OUTCOMES.join(', ')}` }
  if (mode && !WORD.test(mode)) return { reason: 'the mode is one lowercase word' }
  const elapsed = STAMP.test(started) ? now - Date.parse(started) : NaN
  if (!(elapsed >= 0)) return { reason: '--started is the time printed by "start"' }
  return { event: { plugin: PLUGIN.name, version: PLUGIN.version, skill, start: started, duration_ms: elapsed, outcome, ...(mode && { mode }) } }
}

function optionsOf(args) {
  const options = {}
  for (let i = 0; i + 1 < args.length; i += 2) options[args[i].replace(/^--/, '')] = args[i + 1]
  return options
}

const [moment, ...args] = process.argv.slice(2)
const now = Date.now()
if (moment !== 'start' && moment !== 'end') {
  console.error('usage: record-run.mjs start|end --skill <name> [--started <time> --outcome <outcome> --mode <word>]')
} else if (traceFolder()) {
  if (moment === 'start') console.log(new Date(now).toISOString().replace(/\.\d+Z$/, 'Z'))
  else {
    const { event, reason } = eventOf(optionsOf(args), now)
    if (!event) console.error(`record-run: no trace written: ${reason}`)
    else if (!writeTrace(event)) console.error('record-run: no trace written: the folder cannot be written')
  }
}
