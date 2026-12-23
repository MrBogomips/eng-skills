#!/usr/bin/env bash
# Runs the traced scripts of one plugin with a trace folder set, and checks that each run wrote its event. The
# caller then checks the format of the events with the hub.
# Usage: HARNESS_TRACE_DIR=<absolute folder> bash .github/scripts/write-traces.sh <plugin>    (at the repository root)
set -euo pipefail

plugin="${1:?plugin name}"
traces="${HARNESS_TRACE_DIR:?absolute trace folder}"
cd "plugins/${plugin}"
root="$PWD"

expect_events() {
  local found
  found="$(wc -l < "${traces}/${plugin}.jsonl")"
  if [ "${found}" -ne "$1" ]; then
    echo "::error::${plugin}: ${found} events written, $1 expected"
    exit 1
  fi
}

case "${plugin}" in
  eng-skills)
    for script in skills/adr/scripts/adr_index.py skills/api-design/scripts/api_contract.py \
      skills/cicd-pipelines/scripts/ci_metrics.py skills/docs-impact/scripts/docs_impact.py \
      skills/technical-writing/scripts/scan_leaks.py skills/technical-writing/scripts/check_fidelity.py \
      skills/safe-migration/scripts/change_plans.py; do
      python3 "${script}" --help > /dev/null
    done
    python3 skills/test-strategy/scripts/skipped_tests.py --count --root evals/shared/kiln/main > /dev/null
    # The event of a skill's own run.
    started="$(python3 scripts/record_run.py start --skill test-strategy)"
    python3 scripts/record_run.py end --skill test-strategy --started "${started}" --outcome ok --mode survey
    expect_events 9
    ;;
  ops-skills)
    python3 skills/delivery/scripts/ci_metrics.py --repo o/r --input tests/fixtures/cicd/clean > /dev/null
    # In an empty project these fail by design; the event is what matters.
    cd "$(mktemp -d)"
    python3 "${root}/skills/delivery/scripts/migrate_tailoring.py" || true
    python3 "${root}/skills/delivery/scripts/delivery_gates.py" map || true
    python3 "${root}/skills/observability/scripts/observability.py" objectives || true
    python3 "${root}/skills/environments/scripts/environments.py" settings || true
    python3 "${root}/skills/resilience/scripts/resilience.py" data || true
    python3 "${root}/skills/release-rollout/scripts/rollout.py" release || true
    python3 "${root}/skills/incident-readiness/scripts/incidents.py" due || true
    python3 "${root}/skills/performance-engineering/scripts/performance.py" objectives || true
    # The event of a skill's own run.
    started="$(python3 "${root}/scripts/record_run.py" start --skill observability)"
    python3 "${root}/scripts/record_run.py" end --skill observability --started "${started}" --outcome ok --mode review
    expect_events 10
    ;;
  sec-skills)
    script=skills/supply-chain/scripts/supply_chain.py
    project="$(mktemp -d)"
    stamp="$(python3 "${script}" skill-run)"
    python3 "${script}" survey --root "${project}" > /dev/null
    status=0
    python3 "${script}" check toolchain --root "${project}" > /dev/null || status=$?
    test "${status}" -eq 2 # not run: the project has no toolchain file
    python3 "${script}" select --since HEAD --root "${project}" > /dev/null
    python3 "${script}" skill-run --since "${stamp}" --outcome ok > /dev/null
    script=skills/access-control/scripts/access_control.py
    stamp="$(python3 "${script}" skill-run)"
    python3 "${script}" inventory --root "${root}/evals/fixtures/docks-net" > /dev/null
    status=0
    python3 "${script}" check role-map --root "${project}" > /dev/null || status=$?
    test "${status}" -eq 2 # not run: the project has no tailoring
    python3 "${script}" skill-run --since "${stamp}" --outcome ok > /dev/null
    script=skills/data-protection/scripts/data_protection.py
    stamp="$(python3 "${script}" skill-run)"
    status=0
    python3 "${script}" check census-values --root "${project}" > /dev/null || status=$?
    test "${status}" -eq 2 # not run: the project has no tailoring
    python3 "${script}" skill-run --since "${stamp}" --outcome ok > /dev/null
    script=skills/threat-modeling/scripts/threat_modeling.py
    stamp="$(python3 "${script}" skill-run)"
    status=0
    python3 "${script}" check model-current --root "${project}" > /dev/null || status=$?
    test "${status}" -eq 2 # not run: the project has no tailoring
    python3 "${script}" skill-run --since "${stamp}" --outcome ok > /dev/null
    expect_events 11
    ;;
  *)
    echo "::error::${plugin}: list its traced scripts in .github/scripts/write-traces.sh"
    exit 1
    ;;
esac
