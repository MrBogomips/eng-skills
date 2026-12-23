// The error codes the API declares against the states of the screens: none without a state, none made up.
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import path from 'node:path'
import { missing } from './coverage.mjs'
import { NotRunError } from './outcome.mjs'
import { parseYaml, readFrontMatter, setting } from './project.mjs'
import { finding } from './report.mjs'

/** The codes of `Schema`, or of `Schema.field`, in the components of an OpenAPI document. */
function declaredCodes(document, name) {
  const schemas = document?.components?.schemas ?? {}
  const dot = name in schemas ? -1 : name.lastIndexOf('.')
  const [schema, field] = dot < 0 ? [name, null] : [name.slice(0, dot), name.slice(dot + 1)]
  const follow = (node, depth = 0) => {
    const ref = node?.$ref
    if (typeof ref !== 'string' || !ref.startsWith('#/') || depth > 10) return node
    return follow(ref.slice(2).split('/').reduce((at, key) => at?.[key.replace(/~1/g, '/').replace(/~0/g, '~')], document), depth + 1)
  }
  const parts = (node, keys) => keys.flatMap((key) => (Array.isArray(node?.[key]) ? node[key] : [])).map((part) => follow(part))
  const declarations = (node, depth = 0) => {
    if (!node || depth > 10) return []
    return [node.properties?.[field], ...parts(node, ['allOf']).flatMap((part) => declarations(part, depth + 1))].filter(Boolean)
  }
  const codesOf = (node, depth = 0) => {
    if (!node || depth > 10) return []
    if (Array.isArray(node.enum)) return node.enum
    return node.const !== undefined ? [node.const] : parts(node, ['oneOf', 'anyOf', 'allOf']).flatMap((part) => codesOf(part, depth + 1))
  }
  const top = follow(schemas[schema])
  const codes = field ? declarations(top).flatMap((node) => codesOf(follow(node))) : codesOf(top)
  if (codes.length === 0) throw new NotRunError(`"${name}" of the setting "api_error_schema" is no list of codes (an enum, or constants) in the API contract`)
  return [...new Set(codes.filter((code) => code !== null).map(String))]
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
  const text = readFileSync(path.join(root, contract), 'utf8')
  const declared = declaredCodes(parseYaml(root, text, contract), String(schema))
  const at = (code) => `${contract}:${text.split('\n').findIndex((l) => l.split(/[^\w.-]+/).includes(code)) + 1 || 1}`
  const matrices = codesOfMatrices(root, setting(settings, 'matrices_dir'))
  const without = (settings.api_errors_without_state ?? []).map(String)
  const covered = new Set([...matrices.flatMap((m) => m.codes), ...without])
  const findings = declared.filter((code) => !covered.has(code)).map((code) => ({ ...missing('UI-C8', at(code), `error code ${code} has no state in any matrix`), key: `${contract}#${code}` }))
  for (const { rel, codes } of matrices) {
    for (const code of new Set(codes)) if (!declared.includes(code)) findings.push(finding('UI-C8', `${rel}:1`, `error code ${code} is not in the API contract`))
  }
  for (const code of without) if (!declared.includes(code)) findings.push(finding('UI-C8', contract, `error code ${code} of "api_errors_without_state" is not in the API contract`))
  return { findings, notes: [`${declared.length} error codes of ${contract} compared with the states`] }
}
