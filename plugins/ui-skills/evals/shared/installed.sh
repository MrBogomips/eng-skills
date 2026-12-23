#!/usr/bin/env bash
# Adds to the project what step 1 of the setup leaves: tailoring, scripts and baseline, taken from the plugin itself.
set -euo pipefail
skills="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../skills" && pwd)"
mkdir -p .ui-skills/scripts/lib ui/violations
for skill in setup check tokens kit feature prototype; do
  sed -e 's#^kit_dir: src/kit#kit_dir: src/components#' -e 's#^features_dir: src/features#features_dir: src/pages#' \
    -e 's#^base_ref: origin/main#base_ref: main#' "$skills/ui-$skill/assets/tailoring.md" > ".ui-skills/ui-$skill.md"
done
# Enough to show that the checks are installed, and their version.
cp "$skills/ui-check/scripts/ui-check.mjs" .ui-skills/scripts/
cp "$skills/ui-check/scripts/lib/trace.mjs" .ui-skills/scripts/lib/
printf '{\n  "version": 1,\n  "counts": {}\n}\n' > ui/violations/baseline.json
