import { existsSync, mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

export const SETTINGS = {
  source_dir: 'src',
  scan_dirs: ['src', 'tests', '.storybook'],
  tokens_out: 'src/tokens',
  primitive_token_prefixes: ['color-palette-', 'space-scale-'],
  kit_dir: 'src/kit',
  kit_class_prefix: 'kit-',
  contracts_dir: 'ui/contracts',
  proposals_dir: 'ui/proposals',
  features_dir: 'src/features',
  matrices_dir: 'ui/features',
  container_suffix: '.container.tsx',
  data_dir: 'src/data',
  prototype_dir: 'src/prototype',
  visual_dir: 'ui/visual',
  violations_baseline: 'ui/violations/baseline.json',
  protected_in_feature_changes: ['ui/visual/**', 'ui/violations/**', '.ui-skills/**', '.oxlintrc.json', '/.github/**'],
}

/** Writes a project with the given files into a new temporary folder and returns its root. */
export function project(files = {}, settings = SETTINGS) {
  const root = mkdtempSync(path.join(tmpdir(), 'ui-check-'))
  const all = {
    'package.json': '{"name": "fixture", "private": true}',
    '.ui-skills/ui-check.md': `---\n${JSON.stringify(settings, null, 2)}\n---\n\n# Tailoring\n`,
    ...files,
  }
  for (const [rel, text] of Object.entries(all)) {
    mkdirSync(path.dirname(path.join(root, rel)), { recursive: true })
    writeFileSync(path.join(root, rel), text)
  }
  // The scripts load their dependencies from the project: lend them the ones of the project running the tests.
  const modules = path.join(process.cwd(), 'node_modules')
  if (existsSync(modules)) symlinkSync(modules, path.join(root, 'node_modules'), 'dir')
  return root
}

export const rulesOf = (findings) => findings.map((f) => f.rule).sort()
