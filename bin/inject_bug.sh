#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/lib.sh"

usage() {
  cat <<'EOF'
Usage:
  ./bin/inject_bug.sh --scenario A
  ./bin/inject_bug.sh --scenario B
  ./bin/inject_bug.sh --scenario C
  ./bin/inject_bug.sh --revert
  ./bin/inject_bug.sh --status

Scenarios:
  A  Decode priority bug in design/dec/dec_decode_ctl.sv
  B  Store-buffer forwarding bug in design/lsu/lsu_stbuf.sv
  C  Branch-target update bug in design/ifu/ifu_bp_ctl.sv
EOF
}

repo="$(repo_root)"
state_dir="$(workspace_root)/artifacts/bug-state"
mkdir -p "$state_dir"

scenario="${SCENARIO:-}"
mode="inject"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --scenario)
      scenario="${2:-}"
      shift 2
      ;;
    --revert)
      mode="revert"
      shift
      ;;
    --status)
      mode="status"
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

scenario_target() {
  case "$1" in
    A) printf '%s\n' "$repo/design/dec/dec_decode_ctl.sv" ;;
    B) printf '%s\n' "$repo/design/lsu/lsu_stbuf.sv" ;;
    C) printf '%s\n' "$repo/design/ifu/ifu_bp_ctl.sv" ;;
    *) return 1 ;;
  esac
}

scenario_original() {
  case "$1" in
    A) printf '%s\n' "                                  (~i1_dp.alu & i1_rs2_class_d.sec & i1_rs2_match_e1_e3 & ~i1_dp.store) & ~disable_secondary);" ;;
    B) printf '%s\n' "   assign jit_in_same_region = ((addr_in_pic_dc2 & addr_in_pic_dc3) | (addr_in_dccm_dc2 & addr_in_dccm_dc3)) &" ;;
    C) printf '%s\n' "   assign exu_mp_tgt[11:0]  = exu_mp_pkt.toffset[11:0] ;  // target offset" ;;
    *) return 1 ;;
  esac
}

scenario_patched() {
  case "$1" in
    A) printf '%s\n' "                                  (~i1_dp.alu & i1_rs2_class_d.sec & i1_rs2_match_e1_e3 & ~i1_dp.store & ~disable_secondary));" ;;
    B) printf '%s\n' "   assign jit_in_same_region = ((addr_in_pic_dc2 & addr_in_pic_dc3) & (addr_in_dccm_dc2 & addr_in_dccm_dc3)) &" ;;
    C) printf '%s\n' "   assign exu_mp_tgt[11:0]  = exu_mp_pkt.boffset[11:0] ;  // target offset" ;;
    *) return 1 ;;
  esac
}

replace_once() {
  local path="$1"
  local before="$2"
  local after="$3"

  python3 - "$path" "$before" "$after" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
before = sys.argv[2]
after = sys.argv[3]
text = path.read_text()

if before not in text:
    sys.stderr.write(f"Expected snippet not found in {path}\n")
    sys.exit(1)

if text.count(before) != 1:
    sys.stderr.write(f"Snippet not unique in {path}\n")
    sys.exit(1)

path.write_text(text.replace(before, after, 1))
PY
}

status() {
  local any_active=0
  for key in A B C; do
    if [[ -f "$state_dir/${key}.active" ]]; then
      echo "Scenario $key: active"
      any_active=1
    else
      echo "Scenario $key: inactive"
    fi
  done
  [[ $any_active -eq 1 ]] || echo "No injected bugs are active."
}

revert_all() {
  for key in A B C; do
    if [[ -f "$state_dir/${key}.active" ]]; then
      replace_once "$(scenario_target "$key")" "$(scenario_patched "$key")" "$(scenario_original "$key")"
      rm -f "$state_dir/${key}.active"
      echo "Reverted scenario $key"
    fi
  done
}

if [[ "$mode" == "status" ]]; then
  status
  exit 0
fi

if [[ "$mode" == "revert" ]]; then
  revert_all
  exit 0
fi

if [[ -z "$scenario" ]]; then
  echo "Missing --scenario" >&2
  usage >&2
  exit 1
fi

if ! scenario_target "$scenario" >/dev/null; then
  echo "Unsupported scenario: $scenario" >&2
  exit 1
fi

revert_all
replace_once "$(scenario_target "$scenario")" "$(scenario_original "$scenario")" "$(scenario_patched "$scenario")"
touch "$state_dir/${scenario}.active"
echo "Injected scenario $scenario into $(scenario_target "$scenario")"
