// Outcomes of a check and of a level. A part that did not run is never reported as passed.
export const PASS = 'pass'
export const FAIL = 'fail'
export const NOT_RUN = 'not-run'

export const EXIT = { [PASS]: 0, [FAIL]: 1, [NOT_RUN]: 3 }
export const USAGE_ERROR = 2

/** Error that stops a check before it could judge anything: reported as not run. */
export class NotRunError extends Error {}

/** Combines outcomes: any failure fails; otherwise anything not run makes the whole not run. */
export function combine(outcomes) {
  if (outcomes.includes(FAIL)) return FAIL
  if (outcomes.includes(NOT_RUN)) return NOT_RUN
  return PASS
}

export function outcomeOfExit(status) {
  if (status === 0) return PASS
  if (status === EXIT[NOT_RUN]) return NOT_RUN
  return FAIL
}
