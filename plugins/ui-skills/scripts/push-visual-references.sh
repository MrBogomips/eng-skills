#!/usr/bin/env bash
# Renders the visual references of the trial project and pushes them, alone, to the branch
# visual-references/<source branch>, based on the target branch. A person opens the pull request from it,
# reviews the images and merges it before the change that needs them.
# Runs in CI only, from the trial folder, after the slow level built Storybook.
set -euo pipefail

: "${SOURCE:?source branch}" "${BASE:?base branch}"
node .ui-skills/scripts/ui-check.mjs visual --update

branch="visual-references/${SOURCE}"
references="$(git rev-parse --show-prefix)ui/visual"
work="$(mktemp -d)"
git fetch --quiet origin "${BASE}"
git worktree add --quiet --detach "${work}" "origin/${BASE}"
mkdir -p "${work}/${references}"
find "${work}/${references}" -name '*.png' -delete
cp ui/visual/*.png "${work}/${references}/"

cd "${work}"
git add --all "${references}"
if git diff --cached --quiet; then
  echo "The references on ${BASE} already match: nothing to push."
  exit 0
fi
git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit --quiet -m "test(visual): references for ${SOURCE}"
git push --quiet --force origin "HEAD:refs/heads/${branch}"
url="${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/compare/${BASE}...${branch}?expand=1"
echo "::warning::Candidate visual references pushed to ${branch}. Review them and open a pull request: ${url}"
echo "Candidate visual references: [open a pull request from ${branch}](${url})" >> "${GITHUB_STEP_SUMMARY}"
