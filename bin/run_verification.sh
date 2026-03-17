#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/lib.sh"

usage() {
  cat <<'EOF'
Usage:
  ./bin/run_verification.sh [test-name] [options]

Options:
  --target <target>        VeeR target configuration (default: default)
  --snapshot <snapshot>    Snapshot name (default: target name)
  --conf-params <params>   Extra veer.config params passed to Makefile
  --toolchain              Build test from source with riscv64-unknown-elf-gcc
  --debug                  Enable waveform generation
  --emit-webhook           POST failure payload to JIRA automation webhook
  --help                   Show this help

Environment:
  JIRA_AUTOMATION_WEBHOOK_URL   Incoming webhook that your JIRA automation listens to
  JIRA_PROJECT_KEY              Optional project key included in payload metadata
  JIRA_ISSUE_TYPE               Optional issue type included in payload metadata
EOF
}

test_name="hello_world"
target="default"
snapshot=""
use_toolchain=0
debug=0
emit_webhook=0
conf_params=""

if [[ $# -gt 0 && "$1" != --* ]]; then
  test_name="$1"
  shift
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      target="${2:-}"
      shift 2
      ;;
    --snapshot)
      snapshot="${2:-}"
      shift 2
      ;;
    --conf-params)
      conf_params="${2:-}"
      shift 2
      ;;
    --toolchain)
      use_toolchain=1
      shift
      ;;
    --debug)
      debug=1
      shift
      ;;
    --emit-webhook)
      emit_webhook=1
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

if [[ -z "$snapshot" ]]; then
  snapshot="$target"
fi

ensure_container
run_dir="$(fresh_run_dir "$test_name")"
repo="$(repo_root)"

run_log="$run_dir/run.log"
meta_json="$run_dir/metadata.json"
summary_md="$run_dir/summary.md"
jira_json="$run_dir/jira-automation-payload.json"
cloud_brief="$run_dir/cloud-agent-brief.md"

make_vars=(
  "RV_ROOT=/workspace/Cores-VeeR-EH1"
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

make_cmd="cd /workspace/Cores-VeeR-EH1 && rm -f program.hex exec.log console.log trace_port.csv sim.vcd && make -f \$RV_ROOT/tools/Makefile clean >/dev/null && make -f \$RV_ROOT/tools/Makefile ${make_vars[*]} verilator"

set +e
compose_exec "$make_cmd" >"$run_log" 2>&1
run_status=$?
set -e

for maybe_file in exec.log console.log trace_port.csv sim.vcd; do
  if [[ -f "$repo/$maybe_file" ]]; then
    cp "$repo/$maybe_file" "$run_dir/$maybe_file"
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

tail_exec=""
if [[ -f "$run_dir/exec.log" ]]; then
  tail_exec="$(python3 - "$run_dir/exec.log" <<'PY'
from pathlib import Path
import sys
text = Path(sys.argv[1]).read_text(errors="ignore").splitlines()
print("\\n".join(text[-30:]))
PY
)"
fi

cat >"$summary_md" <<EOF
# Verification Summary

- Test: \`$test_name\`
- Target: \`$target\`
- Snapshot: \`$snapshot\`
- Config params: \`${conf_params:-<none>}\`
- Result: \`$result\`
- Toolchain mode: $( [[ $use_toolchain -eq 1 ]] && printf '%s' '`riscv64-unknown-elf-gcc`' || printf '%s' '`canned hex fallback`' )
- Run log: \`$run_log\`

## Tail of Run Output

\`\`\`
$tail_run
\`\`\`
EOF

if [[ "$result" == "failed" ]]; then
  cat >>"$summary_md" <<EOF

## Tail of Exec Trace

\`\`\`
$tail_exec
\`\`\`
EOF
fi

python3 - "$jira_json" <<PY
import json
from pathlib import Path

summary = "[VeeR EH1] " + "$test_name".replace("_", " ") + " verification " + ("failure" if "$result" == "failed" else "pass")

payload = {
    "source": "amd-veer-eh1-demo",
    "projectKey": "${JIRA_PROJECT_KEY:-DEMO}",
    "issueType": "${JIRA_ISSUE_TYPE:-Bug}",
    "summary": summary,
    "result": "$result",
    "test": "$test_name",
    "target": "$target",
    "snapshot": "$snapshot",
    "confParams": "$conf_params",
    "usedToolchain": bool($use_toolchain),
    "artifactDir": "$run_dir",
    "runLog": Path("$run_log").read_text(errors="ignore")[-12000:],
    "execLogTail": Path("$run_dir/exec.log").read_text(errors="ignore")[-12000:] if Path("$run_dir/exec.log").exists() else "",
    "consoleLogTail": Path("$run_dir/console.log").read_text(errors="ignore")[-4000:] if Path("$run_dir/console.log").exists() else "",
    "nextAction": "Create or update a Jira issue, attach the artifact directory path, and let Jira automation fan this out to scoped Cursor cloud agents."
}
Path("$jira_json").write_text(json.dumps(payload, indent=2) + "\\n")
PY

cat >"$cloud_brief" <<EOF
# Cloud Agent Handoff

The verification run for \`$test_name\` on target \`$target\` finished with result \`$result\`.

## Artifact Directory

\`$run_dir\`

## What JIRA Automation Should Do

1. Create or update a bug with the summary from \`$jira_json\`.
2. Attach the run log tail and exec trace tail.
3. Dispatch four scoped Cursor cloud agents in parallel using the prompts in \`bin/investigator-prompts/\`.
4. Have each agent post findings back to the Jira issue as comments.

## Suggested Agent Inputs

- Decode agent: inspect \`design/dec/\`
- LSU agent: inspect \`design/lsu/\`
- IFU agent: inspect \`design/ifu/\`
- Pipeline agent: inspect \`design/exu/\` plus cross-module handoff in \`design/veer.sv\`
EOF

if [[ "$result" == "failed" && $emit_webhook -eq 1 && -n "${JIRA_AUTOMATION_WEBHOOK_URL:-}" ]]; then
  curl -fsSL -X POST \
    -H "Content-Type: application/json" \
    --data @"$jira_json" \
    "$JIRA_AUTOMATION_WEBHOOK_URL" >/dev/null
fi

cat "$summary_md"

if [[ "$result" == "failed" ]]; then
  echo
  echo "Failure artifacts written to $run_dir"
  echo "JIRA automation payload: $jira_json"
  echo "Cloud agent handoff: $cloud_brief"
  exit 1
fi
