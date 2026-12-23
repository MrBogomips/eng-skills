// Checks on what a change touches: the path of a feature, and the files a feature may not change.
import { existsSync } from 'node:fs'
import path from 'node:path'
import { finding } from './report.mjs'
import { declaredPath } from './coverage.mjs'
import { globToRegExp, isComponentFile, isUnder, setting, unitsOf } from './project.mjs'
import { projectStep } from './selection.mjs'

/** Project-relative paths; files outside the project keep a leading "/" and their repository path. */
export function toProjectPaths(files, prefix) {
  return files.map((f) => {
    if (prefix === '') return f
    return isUnder(f, prefix) ? f.slice(prefix.length + 1) : `/${f}`
  })
}

/** Features a change touches: subfolders of the features or matrices folder, and the `flat` ones kept as files. */
export function touchedFeatures(files, featuresDir, matricesDir, flat = new Set()) {
  const features = new Set()
  for (const f of files) {
    for (const dir of [featuresDir, matricesDir]) {
      if (isUnder(f, dir) && f.length > dir.length + 1) {
        const rest = f.slice(dir.replace(/\/+$/, '').length + 1)
        const id = rest.split(rest.includes('/') ? '/' : '.')[0]
        if (rest.includes('/') || flat.has(id)) features.add(id)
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
  const units = unitsOf(root, s.featuresDir)
  const flat = new Set(units.filter((u) => u.rel !== u.dir).map((u) => u.id))
  // A folder of tests or hooks beside the screens is no feature. One with a matrix is, and so is a removed one that
  // held a screen.
  const isFeature = (id) => units.some((u) => u.id === id) || existsSync(path.join(root, s.matricesDir, id)) ||
    (!existsSync(path.join(root, s.featuresDir, id)) && files.some((f) => isComponentFile(f) && isUnder(f, `${s.featuresDir}/${id}`)))
  const features = touchedFeatures(files, s.featuresDir, s.matricesDir, flat).filter(isFeature)
  if (features.length === 0) return { features, path: null, findings: out }
  const protectedRes = s.protectedGlobs.map(globToRegExp)
  for (const f of files) {
    if (protectedRes.some((re) => re.test(f))) {
      out.push(finding('UI-D2', f, 'a feature change may not touch checks, their configuration, thresholds or references'))
    }
  }
  const actual = computedPath(files, s)
  // Matrices, and the path they declare, come with step 2.
  if (projectStep(settings) < 2) return { features, path: actual, findings: out }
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
