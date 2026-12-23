// Severity of every rule a check can report. The plugin's tests keep this map equal to the rule catalogs.
export const SEVERITY = {
  'UI-T1': 'high',
  'UI-T2': 'medium',
  'UI-T3': 'medium',
  'UI-T4': 'medium',
  'UI-K1': 'medium',
  'UI-K2': 'high',
  'UI-K3': 'high',
  'UI-K4': 'high',
  'UI-K5': 'medium',
  'UI-K6': 'medium',
  'UI-K7': 'medium',
  'UI-K8': 'medium',
  'UI-C1': 'high',
  'UI-C2': 'high',
  'UI-C3': 'high',
  'UI-C4': 'medium',
  'UI-C5': 'medium',
  'UI-C6': 'medium',
  'UI-C7': 'medium',
  'UI-C8': 'medium',
  'UI-A1': 'high',
  'UI-A2': 'high',
  'UI-D1': 'high',
  'UI-D2': 'high',
  'UI-D3': 'medium',
  'UI-D4': 'high',
  'UI-D5': 'medium',
  'UI-D6': 'low',
  'UI-D7': 'medium',
  'UI-D8': 'high',
  'UI-D9': 'medium',
  'UI-D10': 'medium',
  'UI-D11': 'low',
  'UI-D12': 'medium',
}

export function severityOf(rule) {
  const severity = SEVERITY[rule]
  if (!severity) throw new Error(`unknown rule ${rule}`)
  return severity
}
