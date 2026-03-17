#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/lib.sh"

usage() {
  cat <<'EOF'
Usage:
  ./bin/run_all_verification.sh [options]

Options:
  --suite <name>           Suite to run: all, existing, new, smoke (default: all)
  --toolchain              Build source tests with riscv64-unknown-elf-gcc
  --emit-webhook           Forward per-test failures to Jira webhook
  --keep-going             Continue running after failures (default behavior)
  --stop-on-fail           Stop at first failing test
  --help                   Show this help
EOF
}

suite="all"
use_toolchain=0
emit_webhook=0
stop_on_fail=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --suite)
      suite="${2:-}"
      shift 2
      ;;
    --toolchain)
      use_toolchain=1
      shift
      ;;
    --emit-webhook)
      emit_webhook=1
      shift
      ;;
    --keep-going)
      stop_on_fail=0
      shift
      ;;
    --stop-on-fail)
      stop_on_fail=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

workspace="$(workspace_root)"
batch_root="$(artifact_root)/batches"
mkdir -p "$batch_root"
batch_dir="$batch_root/$(timestamp)-${suite}"
mkdir -p "$batch_dir"

tests=()

append_test() {
  tests+=("$1|$2|$3")
}

case "$suite" in
  all)
    append_test "hello_world" "" "canned"
    append_test "hello_world_dccm" "" "canned"
    append_test "hello_world_iccm" "-set=iccm_enable" "canned"
    append_test "cmark" "" "canned"
    append_test "cmark_dccm" "" "canned"
    append_test "cmark_iccm" "-set=iccm_enable" "canned"
    append_test "dhry" "" "canned"
    append_test "branch_stress" "" "source"
    append_test "load_store_alias" "" "source"
    append_test "byte_lane_walk" "" "source"
    append_test "memcpy_dccm" "" "source"
    append_test "csr_smoke" "" "source"
    append_test "counter_smoke" "" "source"
    append_test "mul_div_stress" "" "source"
    append_test "pipeline_hazard" "" "source"
    append_test "stack_walk" "" "source"
    append_test "crc_walk" "" "source"
    ;;
  existing)
    append_test "hello_world" "" "canned"
    append_test "hello_world_dccm" "" "canned"
    append_test "hello_world_iccm" "-set=iccm_enable" "canned"
    append_test "cmark" "" "canned"
    append_test "cmark_dccm" "" "canned"
    append_test "cmark_iccm" "-set=iccm_enable" "canned"
    append_test "dhry" "" "canned"
    ;;
  new)
    append_test "branch_stress" "" "source"
    append_test "load_store_alias" "" "source"
    append_test "byte_lane_walk" "" "source"
    append_test "memcpy_dccm" "" "source"
    append_test "csr_smoke" "" "source"
    append_test "counter_smoke" "" "source"
    append_test "mul_div_stress" "" "source"
    append_test "pipeline_hazard" "" "source"
    append_test "stack_walk" "" "source"
    append_test "crc_walk" "" "source"
    ;;
  smoke)
    append_test "hello_world" "" "canned"
    append_test "branch_stress" "" "source"
    append_test "csr_smoke" "" "source"
    append_test "hello_world_dccm" "" "canned"
    ;;
  *)
    echo "Unsupported suite: $suite" >&2
    exit 1
    ;;
esac

summary_md="$batch_dir/summary.md"
summary_json="$batch_dir/results.json"

pass_count=0
fail_count=0
json_items=""
toolchain_label='hybrid default'

if [[ $use_toolchain -eq 1 ]]; then
  toolchain_label='riscv64-unknown-elf-gcc'
fi

cat >"$summary_md" <<EOF
# Batch Verification Summary

- Suite: $suite
- Toolchain mode: $toolchain_label
- Batch directory: $batch_dir

## Results

| Test | Config Params | Result | Artifact Dir |
| --- | --- | --- | --- |
EOF

for entry in "${tests[@]}"; do
  test_name="${entry%%|*}"
  rest="${entry#*|}"
  conf_params="${rest%%|*}"
  build_mode="${rest#*|}"
  cmd=( "./bin/run_verification.sh" "$test_name" )

  if [[ -n "$conf_params" ]]; then
    cmd+=( "--conf-params" "$conf_params" )
  fi
  if [[ $use_toolchain -eq 1 || "$build_mode" == "source" ]]; then
    cmd+=( "--toolchain" )
  fi
  if [[ $emit_webhook -eq 1 ]]; then
    cmd+=( "--emit-webhook" )
  fi

  run_output="$batch_dir/${test_name}.stdout"
  set +e
  "${cmd[@]}" >"$run_output" 2>&1
  cmd_status=$?
  set -e

  artifact_dir="$(python3 - "$run_output" <<'PY'
from pathlib import Path
import sys

tick = chr(96)
for line in Path(sys.argv[1]).read_text(errors="ignore").splitlines():
    if line.startswith("- Run log: "):
        value = line.split(": ", 1)[1].strip().replace(tick, "")
        if value.endswith("/run.log"):
            print(value[:-8])
            break
else:
    print("")
PY
)"

  result="passed"
  if [[ $cmd_status -ne 0 ]]; then
    result="failed"
  fi

  if [[ "$result" == "passed" ]]; then
    pass_count=$((pass_count + 1))
  else
    fail_count=$((fail_count + 1))
  fi

  printf '| %s | %s | %s | %s |\n' \
    "$test_name" "${conf_params:-<none>}" "$result" "${artifact_dir:-<unknown>}" >>"$summary_md"

  if [[ -n "$json_items" ]]; then
    json_items="$json_items,"
  fi
  json_items="$json_items{\"test\":\"$test_name\",\"conf_params\":\"$conf_params\",\"result\":\"$result\",\"artifact_dir\":\"$artifact_dir\"}"

  if [[ $stop_on_fail -eq 1 && "$result" == "failed" ]]; then
    break
  fi
done

cat >>"$summary_md" <<EOF

## Totals

- Passed: $pass_count
- Failed: $fail_count
EOF

printf '{\n  "suite": "%s",\n  "passed": %d,\n  "failed": %d,\n  "results": [%s]\n}\n' \
  "$suite" "$pass_count" "$fail_count" "$json_items" >"$summary_json"

cat "$summary_md"

if [[ $fail_count -ne 0 ]]; then
  exit 1
fi
