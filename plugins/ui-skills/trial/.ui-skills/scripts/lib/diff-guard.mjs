// Checks on what a change touches: the path of a feature, and the files a feature may not change.
import { finding } from './report.mjs'
import { declaredPath } from './coverage.mjs'
import { globToRegExp, isUnder, setting } from './project.mjs'

/** Project-relative paths; files outside the project keep a leading "/" and their repository path. */
export function toProjectPaths(files, prefix) {
  return files.map((f) => {
    if (prefix === '') return f
    return isUnder(f, prefix) ? f.slice(prefix.length + 1) : `/${f}`
  })
}

export function touchedFeatures(files, featuresDir, matricesDir) {
  const features = new Set()
  for (const f of files) {
    for (const dir of [featuresDir, matricesDir]) {
      if (isUnder(f, dir) && f.length > dir.length + 1) {
        const rest = f.slice(dir.replace(/\/+$/, '').length + 1)
        if (rest.includes('/')) features.add(rest.split('/')[0])
      }
    }
  }
  return [...features].sort()
}

export function computedPath(files, s) {
  if (files.some((f) => isUnder(f, s.prototypeDir))) return 'new-flow'
  if (files.some((f) => [s.kitDir, s.contractsDir, s.proposalsDir].some((d) => isUnder(f, d)))) return 'component'
  return 'composition'
}

export function guardContext(settings) {
  return {
    featuresDir: setting(settings, 'features_dir'),
    matricesDir: setting(settings, 'matrices_dir'),
    kitDir: setting(settings, 'kit_dir'),
    contractsDir: setting(settings, 'contracts_dir'),
    proposalsDir: setting(settings, 'proposals_dir'),
    prototypeDir: setting(settings, 'prototype_dir'),
    visualDir: setting(settings, 'visual_dir'),
    protectedGlobs: setting(settings, 'protected_in_feature_changes'),
  }
}

/** All findings on a change, given its files relative to the project root. */
export function guardChange(root, settings, files) {
  const s = guardContext(settings)
  const out = []
  const visual = files.filter((f) => isUnder(f, s.visualDir))
  if (visual.length > 0 && visual.length < files.length) {
    out.push(finding('UI-D1', visual[0], 'visual references change together with other files: give them a pull request of their own'))
  }
  const features = touchedFeatures(files, s.featuresDir, s.matricesDir)
  if (features.length === 0) return { features, path: null, findings: out }
  const protectedRes = s.protectedGlobs.map(globToRegExp)
  for (const f of files) {
    if (protectedRes.some((re) => re.test(f))) {
      out.push(finding('UI-D2', f, 'a feature change may not touch checks, their configuration, thresholds or references'))
    }
  }
  const actual = computedPath(files, s)
  for (const feature of features) {
    const declared = declaredPath(root, settings, feature)
    if (declared === null) {
      out.push(finding('UI-C2', `${s.featuresDir}/${feature}`, 'feature without a state matrix: its path is not declared'))
    } else if (declared === 'composition' && actual !== 'composition') {
      out.push(finding('UI-C1', `${s.matricesDir}/${feature}/states.md:1`, `declared "composition", but the change touches the ${actual === 'component' ? 'kit' : 'prototype'}: path "${actual}"`))
    }
  }
  return { features, path: actual, findings: out }
}
