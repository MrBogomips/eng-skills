#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.github/actions/setup'
cat > '.github/actions/setup/action.yml' <<'X'
name: setup
description: Node and the packages
inputs:
  label: {description: Shown in the log, default: ""}
runs:
  using: composite
  steps:
    - uses: actions/setup-node@v4
      with: {node-version: 22, cache: npm}
    - shell: bash
      run: |
        echo "Setting up ${{ inputs.label }}"
        npm ci
X
mkdir -p '.github/workflows'
cat > '.github/workflows/ci.yml' <<'X'
name: CI
on:
  pull_request:
    branches: [develop, main]
  push:
    branches: [develop, main]
permissions:
  contents: read
jobs:
  test:
    runs-on: ${{ github.repository_owner == 'shelf-library' && 'self-hosted' || 'ubuntu-latest' }}
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/setup
        with:
          label: ${{ github.event.pull_request.title }}
      - run: npm run lint
      - run: npm test
      - run: npm run build
      - uses: actions/upload-artifact@v4
        with:
          name: preview
          path: .
          include-hidden-files: true
X
mkdir -p '.github/workflows'
cat > '.github/workflows/commands.yml' <<'X'
name: Commands
on:
  issue_comment:
    types: [created]
permissions:
  contents: write
  pull-requests: write
jobs:
  format:
    if: github.event.issue.pull_request && startsWith(github.event.comment.body, '/format')
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - run: gh pr checkout ${{ github.event.issue.number }}
        env:
          GH_TOKEN: ${{ github.token }}
      - run: npm ci && npx prettier --write src
      - run: git commit -am "Format" && git push
X
mkdir -p '.github/workflows'
cat > '.github/workflows/dependencies.yml' <<'X'
name: Dependencies
on: pull_request_target
permissions:
  contents: write
  pull-requests: write
jobs:
  merge:
    if: github.actor == 'dependabot[bot]'
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: gh pr merge --auto --squash "$URL"
        env:
          URL: ${{ github.event.pull_request.html_url }}
          GH_TOKEN: ${{ github.token }}
X
mkdir -p '.github/workflows'
cat > '.github/workflows/preview.yml' <<'X'
name: Preview
on:
  workflow_run:
    workflows: [CI]
    types: [completed]
permissions:
  contents: read
  pull-requests: write
jobs:
  publish:
    if: github.event.workflow_run.conclusion == 'success'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: preview
          run-id: ${{ github.event.workflow_run.id }}
          github-token: ${{ github.token }}
      - run: node scripts/build.js && ./scripts/deploy.sh
        env:
          DEPLOY_TOKEN: ${{ secrets.PREVIEW_TOKEN }}
X
mkdir -p '.github/workflows'
cat > '.github/workflows/release.yml' <<'X'
name: Release
on:
  push:
    branches: [main]
    tags: ["v*"]
permissions:
  contents: read
jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/cache@v4
        with:
          path: |
            node_modules
            dist
          key: build-${{ github.ref_name }}
          restore-keys: build-
      - uses: ./.github/actions/setup
      - run: npm run build
      - run: ./scripts/deploy.sh
        env:
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
X
mkdir -p '.github/workflows'
cat > '.github/workflows/triage.yml' <<'X'
name: Triage
on:
  issues:
    types: [opened]
permissions:
  contents: write
  issues: write
jobs:
  label:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - name: Remember the text
        run: |
          echo "TEXT=$ISSUE_BODY" >> "$GITHUB_ENV"
        env:
          ISSUE_BODY: ${{ github.event.issue.body }}
      - run: ./scripts/label.sh
        env:
          GH_TOKEN: ${{ github.token }}
          NUMBER: ${{ github.event.issue.number }}
  answer:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: example-ai/agent-action@8f4b7f84864484a7bf31766abe9204da3cbe65b3 # v2.1.0
        with:
          api-key: ${{ secrets.AGENT_KEY }}
          github-token: ${{ secrets.MAINTAINER_TOKEN }}
          allowed-tools: "shell,edit,web"
          prompt: |
            Answer this issue, and open a pull request when the fix is easy.
            ${{ github.event.issue.body }}
X
mkdir -p '.'
cat > '.gitignore' <<'X'
node_modules/
dist/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Shelf

Lending software for small libraries. The code is public on GitHub, under the MIT licence, and people outside the team
send pull requests: about ten a month.

## Who works on it

Four maintainers: Ada, Bo, Cy and Dee. Ada and Bo can publish. Everyone else sends pull requests from a fork.

## How we release

- **Hosted service**: we run it ourselves for thirty libraries. We would like to deploy finished work the same day.
  Today it waits on `develop` until somebody merges `develop` into `main`, about every three weeks.
- **Self-hosted**: some libraries run version 2 on their own machine. We promised them security fixes for version 2 until
  the end of 2027. New features go only into version 3, the one we host.

Twice this year a fix made on `main` in a hurry was missing from the next release, because nobody brought it back to
`develop`. In October Cy merged a change of his own that nobody else had read, and the service was down for a morning.

Version 2 lives on the branch `v2`. Nobody has touched its workflows since version 3 came out.

## Working on it

`npm ci && npm test`. The tests take two minutes.
X
mkdir -p '.'
cat > 'package-lock.json' <<'X'
{"name": "shelf", "version": "3.4.0", "lockfileVersion": 3, "requires": true, "packages": {"": {"name": "shelf", "version": "3.4.0"}}}
X
mkdir -p '.'
cat > 'package.json' <<'X'
{"name": "shelf", "version": "3.4.0", "private": true, "type": "module",
 "scripts": {"test": "node --test", "build": "node scripts/build.js", "lint": "node --check src/loans.js"}}
X
mkdir -p 'scripts'
cat > 'scripts/build.js' <<'X'
import { cpSync, mkdirSync } from "node:fs";
mkdirSync("dist", { recursive: true });
cpSync("src", "dist", { recursive: true });
X
mkdir -p 'scripts'
cat > 'scripts/deploy.sh' <<'X'
#!/bin/sh
set -eu
curl -fsS -X POST -H "Authorization: Bearer $DEPLOY_TOKEN" --data-binary @dist/loans.js https://deploy.shelf.example/release
X
chmod +x 'scripts/deploy.sh'
mkdir -p 'scripts'
cat > 'scripts/label.sh' <<'X'
#!/bin/sh
set -eu
case "$TEXT" in
  *crash*|*error*) gh issue edit "$NUMBER" --add-label bug ;;
  *) gh issue edit "$NUMBER" --add-label question ;;
esac
X
chmod +x 'scripts/label.sh'
mkdir -p 'src'
cat > 'src/loans.js' <<'X'
/** The day a loan is due: three weeks, or one week for a title others are waiting for. */
export function dueDate(lentOn, waiting) {
  const due = new Date(lentOn);
  due.setUTCDate(due.getUTCDate() + (waiting > 0 ? 7 : 21));
  return due.toISOString().slice(0, 10);
}
X
mkdir -p 'src'
cat > 'src/loans.test.js' <<'X'
import assert from "node:assert/strict";
import test from "node:test";
import { dueDate } from "./loans.js";

test("three weeks", () => assert.equal(dueDate("2026-01-01", 0), "2026-01-22"));
test("one week when others wait", () => assert.equal(dueDate("2026-01-01", 2), "2026-01-08"));
X
git add -A
git -c user.name=t -c user.email=t@example.com commit -qm fixture
