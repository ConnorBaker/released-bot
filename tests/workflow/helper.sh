#!/usr/bin/env bash
# Exercise the actual helper, CLI, report and commit using a local data repository. Only the build is simulated.
set -euo pipefail
helper=$PWD/.github/verify-provenance
workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT
export GITHUB_WORKSPACE=$workspace GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export PATH="$workspace/tools:$PATH"
cd "$workspace"
mkdir -p tools data/pypi
git init -q data
git -C data config user.name 'Workflow fixture'
git -C data config user.email fixture@example.invalid
echo '[{"kind":"pypi","project":"pkg","id":"pypi/pkg","floor":"1"}]' > sources.json
echo '[]' > acknowledged.json
sha=$(printf 'a%.0s' {1..64})
cat > data/pypi/pkg.json <<JSON
{"pkg-1.0.tar.gz":{"sha256":"$sha","size":10,"uploaded":"2026-01-01T00:00:00Z","yanked":false,"url":"https://example.invalid/pkg.tar.gz"}}
JSON
git -C data add pypi
git -C data commit -qm fixture
# nix build normally creates a link farm. Use a real raw verdict and simulate build and transport errors.
printf '#!%s\n' "$(type -P bash)" > tools/nix
cat >> tools/nix <<'NIX'
set -eu
[[ "$*" == *verdicts.all* && $TEST_CASE != build-error ]] || exit 1
mkdir "$RUNNER_TEMP/verdicts"
if [[ $TEST_CASE == bad ]]; then
  echo '[]' > "$RUNNER_TEMP/verdicts/bad.json"
else
  released-bot --data data verify --raw > "$RUNNER_TEMP/verdicts/pkg.json"
fi
NIX
chmod +x tools/nix
for TEST_CASE in baseline again partial bad build-error crash resolved; do
  export TEST_CASE RUNNER_TEMP="$workspace/$TEST_CASE"
  export GITHUB_OUTPUT="$RUNNER_TEMP/out" GITHUB_STEP_SUMMARY="$RUNNER_TEMP/summary"
  mkdir -p "$RUNNER_TEMP/tool/bin"
  touch "$GITHUB_OUTPUT" "$GITHUB_STEP_SUMMARY"
  if [[ $TEST_CASE == crash ]]; then
    ln -s "$(type -P false)" "$RUNNER_TEMP/tool/bin/released-bot"
  else
    ln -s "$(type -P released-bot)" "$RUNNER_TEMP/tool/bin/released-bot"
  fi
  if [[ $TEST_CASE == partial ]]; then
    printf '{"%s":"fetch-failed"}\n' "$sha" > "$RUNNER_TEMP/index-outcomes.json"
  elif [[ $TEST_CASE == resolved ]]; then
    mkdir -p data/indexes/aa
    printf '100644 blob %.40s\tpkg-1.0/a.py\n' "$sha" > "data/indexes/aa/$sha"
  fi
  before=$(git -C data rev-parse HEAD)
  rc=0
  bash "$helper" > "$RUNNER_TEMP/log" 2>&1 || rc=$?
  if [[ "$rc" != 0 ]]; then cat "$RUNNER_TEMP/log"; fi
  after=$(git -C data rev-parse HEAD)
  out=$RUNNER_TEMP/provenance
  echo "$TEST_CASE: helper exit $rc, $(cat "$GITHUB_OUTPUT")"
  case $TEST_CASE in
    baseline|again|partial)
      test "$rc" = 0
      grep -qx 'blocking=1' "$GITHUB_OUTPUT"
      jq -e '.[0].verdict == "unindexed"' "$out/results.json" >/dev/null
      if [[ $TEST_CASE == baseline ]]; then
        test "$before" != "$after"
        cmp "$out/PROVENANCE.md" data/PROVENANCE.md
      else
        test "$before" = "$after"
        grep -q 'Outstanding (1)' "$GITHUB_STEP_SUMMARY"
      fi
      if [[ $TEST_CASE == partial ]]; then
        grep -q 'fetch-failed' "$out/PROVENANCE.md"
        grep -q 'pending' data/PROVENANCE.md
      fi;;
    resolved)
      test "$rc" = 0
      grep -qx 'blocking=0' "$GITHUB_OUTPUT"
      grep -q 'Resolved (1)' "$GITHUB_STEP_SUMMARY";;
    *)
      test "$rc" != 0
      test ! -s "$GITHUB_OUTPUT"
      test "$before" = "$after"
      test ! -e "$out/status.json";;
  esac
done
