#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/lib.sh"

usage() {
  cat <<'EOF'
Usage:
  run_verification.sh [test-name] [options]

Options:
  --target <target>        VeeR target configuration (default: default)
  --snapshot <snapshot>    Snapshot name (default: target name)
  --conf-params <params>   Extra veer.config params passed to Makefile
  --toolchain              Build test from source with riscv64-unknown-elf-gcc
  --no-debug               Disable waveform generation
  --work-dir <path>        Build and simulate in this directory
  --rv-root <path>         RV_ROOT to build against
  --run-dir <path>         Write artifacts here
  --help                   Show this help
EOF
}

test_name="hello_world"
target="default"
snapshot=""
use_toolchain=0
debug=0
conf_params=""
work_dir=""
rv_root=""
run_dir=""

if [[ $# -gt 0 && "$1" != --* ]]; then
  test_name="$1"
  shift
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) target="${2:-}"; shift 2 ;;
    --snapshot) snapshot="${2:-}"; shift 2 ;;
    --conf-params) conf_params="${2:-}"; shift 2 ;;
    --toolchain) use_toolchain=1; shift ;;
    --no-debug) debug=0; shift ;;
    --work-dir) work_dir="${2:-}"; shift 2 ;;
    --rv-root) rv_root="${2:-}"; shift 2 ;;
    --run-dir) run_dir="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 1 ;;
  esac
done

if [[ -z "$snapshot" ]]; then
  snapshot="$target"
fi

ensure_container

if [[ -z "$run_dir" ]]; then
  run_dir="$(mktemp -d "${TMPDIR:-/tmp}/veer-bench-run.XXXXXX")"
else
  mkdir -p "$run_dir"
fi

if [[ -z "$rv_root" ]]; then
  rv_root="$(repo_root)"
fi

if [[ ! -d "$rv_root" ]]; then
  echo "RV_ROOT does not exist: $rv_root" >&2
  exit 1
fi

rv_root="$(cd "$rv_root" && pwd)"

if [[ -n "$work_dir" ]]; then
  mkdir -p "$work_dir"
  work_dir="$(cd "$work_dir" && pwd)"
  output_dir="$work_dir"
else
  output_dir="$rv_root"
fi

rv_root_container="$(container_path "$rv_root")"
output_dir_container="$(container_path "$output_dir")"

run_log="$run_dir/run.log"
meta_json="$run_dir/metadata.json"
summary_md="$run_dir/summary.md"

make_vars=(
  "RV_ROOT=$rv_root_container"
  "TEST=$test_name"
  "target=$target"
  "snapshot=$snapshot"
)

if [[ $debug -eq 1 ]]; then
  make_vars+=("debug=1")
fi

if [[ -n "$conf_params" ]]; then
  make_vars+=("CONF_PARAMS=$conf_params")
fi

if [[ $use_toolchain -eq 0 ]]; then
  make_vars+=("GCC_PREFIX=__use_canned_hex__")
fi

if [[ -n "$work_dir" ]]; then
  prepare_cmd="rm -f program.hex exec.log console.log trace_port.csv sim.vcd verilator-build"
else
  prepare_cmd="rm -f program.hex exec.log console.log trace_port.csv sim.vcd && make -f $rv_root_container/tools/Makefile RV_ROOT=$rv_root_container clean >/dev/null"
fi

make_cmd="cd $output_dir_container && $prepare_cmd && make -f $rv_root_container/tools/Makefile ${make_vars[*]} verilator"

set +e
compose_exec "$make_cmd" >"$run_log" 2>&1
run_status=$?
set -e

for maybe_file in exec.log console.log trace_port.csv sim.vcd; do
  if [[ -f "$output_dir/$maybe_file" ]]; then
    cp "$output_dir/$maybe_file" "$run_dir/$maybe_file"
  fi
done

result="failed"
if [[ $run_status -eq 0 ]] && rg -q "TEST_PASSED" "$run_log" && ! rg -q "Errors detected|ERROR!" "$run_log"; then
  result="passed"
fi

python3 - "$meta_json" <<PY
import json
from pathlib import Path

data = {
    "test": "$test_name",
    "target": "$target",
    "snapshot": "$snapshot",
    "conf_params": "$conf_params",
    "used_toolchain": bool($use_toolchain),
    "debug": bool($debug),
    "exit_code": $run_status,
    "result": "$result",
    "rv_root": "$rv_root",
    "work_dir": "$work_dir",
}
Path("$meta_json").write_text(json.dumps(data, indent=2) + "\\n")
PY

tail_run="$(python3 - "$run_log" <<'PY'
from pathlib import Path
import sys
text = Path(sys.argv[1]).read_text(errors="ignore").splitlines()
print("\\n".join(text[-40:]))
PY
)"

cat >"$summary_md" <<EOF
# Verification Summary

- Test: \`$test_name\`
- Target: \`$target\`
- Result: \`$result\`
- Run log: \`$run_log\`

## Tail of Run Output

\`\`\`
$tail_run
\`\`\`
EOF

cat "$summary_md"

if [[ "$result" == "failed" ]]; then
  exit 1
fi
