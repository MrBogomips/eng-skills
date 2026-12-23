#!/usr/bin/env bash
# Renders the visual references and pushes them, alone, to the branch visual-references/<source branch>, based on the
# target branch. A person reviews the images in a pull request from it, and merges it before the change that needs them.
# Runs in CI only, from the project's root, after Storybook is built, with UI_VISUAL_REFERENCES=write.
# The folder is the tailoring's visual_dir. The branch is written to GITHUB_OUTPUT when there is one.
set -euo pipefail

: "${SOURCE:?source branch}" "${BASE:?base branch}"
visual="$(node --input-type=module -e "import { loadSettings, setting } from './.ui-skills/scripts/lib/project.mjs'; console.log(setting(loadSettings('.'), 'visual_dir'))")"
node .ui-skills/scripts/ui-check.mjs visual --update

branch="visual-references/${SOURCE}"
references="$(git rev-parse --show-prefix)${visual}"
work="$(mktemp -d)"
git fetch --quiet origin "${BASE}"
git worktree add --quiet --detach "${work}" "origin/${BASE}"
mkdir -p "${work}/${references}"
find "${work}/${references}" -name '*.png' -delete
cp "${visual}"/*.png "${work}/${references}/"

cd "${work}"
git add --all "${references}"
if git diff --cached --quiet; then
  echo "The references on ${BASE} already match: nothing to push."
  exit 0
fi
git -c user.name="${GIT_USER_NAME:-github-actions[bot]}" \
  -c user.email="${GIT_USER_EMAIL:-41898282+github-actions[bot]@users.noreply.github.com}" \
  commit --quiet -m "test(visual): references for ${SOURCE}"
git push --quiet --force origin "HEAD:refs/heads/${branch}"
echo "Candidate visual references pushed to ${branch}: review them in a pull request into ${BASE}."
if [ -n "${GITHUB_OUTPUT:-}" ]; then echo "branch=${branch}" >> "${GITHUB_OUTPUT}"; fi
if [ -n "${GITHUB_REPOSITORY:-}" ]; then
  url="${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/compare/${BASE}...${branch}?expand=1"
  echo "::warning::Candidate visual references pushed to ${branch}. Review them in a pull request: ${url}"
  echo "Candidate visual references: [open a pull request from ${branch}](${url})" >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
fi
