// The error codes the API declares against the states of the screens: none without a state, none made up.
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import path from 'node:path'
import { missing } from './coverage.mjs'
import { NotRunError } from './outcome.mjs'
import { parseYaml, readFrontMatter, setting } from './project.mjs'
import { finding } from './report.mjs'

/** The codes of `Schema`, or of `Schema.field`, in the components of an OpenAPI document. */
function declaredCodes(document, name) {
  const [schema, field] = String(name).split('.')
  const follow = (node, depth = 0) => {
    const ref = node?.$ref
    if (typeof ref !== 'string' || !ref.startsWith('#/') || depth > 10) return node
    return follow(ref.slice(2).split('/').reduce((at, key) => at?.[key.replace(/~1/g, '/').replace(/~0/g, '~')], document), depth + 1)
  }
  let node = follow(document?.components?.schemas?.[schema])
  if (field) node = follow(node?.properties?.[field])
  if (!Array.isArray(node?.enum)) throw new NotRunError(`"${name}" of the setting "api_error_schema" is no list of codes (an enum) in the API contract`)
  return node.enum.filter((code) => code !== null).map(String)
}

/** Error codes each matrix gives a state to: the file and its codes. */
function codesOfMatrices(root, matricesDir) {
  const abs = path.join(root, matricesDir)
  if (!existsSync(abs)) return []
  return readdirSync(abs)
    .map((feature) => `${matricesDir}/${feature}/states.md`)
    .filter((rel) => existsSync(path.join(root, rel)))
    .map((rel) => {
      const states = readFrontMatter(root, rel).header?.states
      return { rel, codes: (Array.isArray(states) ? states : []).flatMap((s) => s?.errors ?? []).map(String) }
    })
}

export function checkErrorCodes(root, settings) {
  const contract = settings.api_contract
  const schema = settings.api_error_schema
  if (!contract || !schema) return { findings: [], notes: ['error codes not compared with the states: "api_contract" or "api_error_schema" is not set'] }
  if (!existsSync(path.join(root, contract))) throw new NotRunError(`API contract ${contract} not found`)
  const declared = declaredCodes(parseYaml(root, readFileSync(path.join(root, contract), 'utf8'), contract), schema)
  const matrices = codesOfMatrices(root, setting(settings, 'matrices_dir'))
  const without = (settings.api_errors_without_state ?? []).map(String)
  const covered = new Set([...matrices.flatMap((m) => m.codes), ...without])
  const findings = declared.filter((code) => !covered.has(code)).map((code) => missing('UI-C8', contract, `error code ${code} has no state in any matrix`))
  for (const { rel, codes } of matrices) {
    for (const code of new Set(codes)) if (!declared.includes(code)) findings.push(finding('UI-C8', `${rel}:1`, `error code ${code} is not in the API contract`))
  }
  for (const code of without) if (!declared.includes(code)) findings.push(finding('UI-C8', contract, `error code ${code} of "api_errors_without_state" is not in the API contract`))
  return { findings, notes: [`${declared.length} error codes of ${contract} compared with the states`] }
}
