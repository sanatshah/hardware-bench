#!/usr/bin/env bash
set -euo pipefail

generation_root() {
  cd "$(dirname "${BASH_SOURCE[0]}")" && pwd
}

workspace_root() {
  cd "$(generation_root)/../../../.." && pwd
}

repo_root() {
  local override="${VEER_CORE_ROOT:-}"
  if [[ -n "$override" ]]; then
    printf '%s\n' "$override"
    return
  fi
  printf '%s\n' "$(workspace_root)/Cores-VeeR-EH1"
}

service_name() {
  printf '%s\n' "veer-bench"
}

require_cmd() {
  local cmd="$1"
  command -v "$cmd" >/dev/null 2>&1 || {
    echo "Missing required command: $cmd" >&2
    exit 1
  }
}

ensure_repo_present() {
  local root
  root="$(repo_root)"
  [[ -f "$root/tools/Makefile" ]] || {
    echo "Expected VeeR core at $root (tools/Makefile missing)" >&2
    exit 1
  }
}

ensure_container() {
  require_cmd docker
  ensure_repo_present
  (
    cd "$(workspace_root)"
    docker compose -f infra/veer/docker-compose.yml up -d --build "$(service_name)" >/dev/null
  )
}

compose_exec() {
  (
    cd "$(workspace_root)"
    docker compose -f infra/veer/docker-compose.yml exec -T "$(service_name)" bash -lc "$1"
  )
}

container_path() {
  local host_path="$1"
  local workspace
  workspace="$(workspace_root)"

  case "$host_path" in
    "$workspace")
      printf '%s\n' "/workspace"
      ;;
    "$workspace"/*)
      printf '%s\n' "/workspace/${host_path#"$workspace"/}"
      ;;
    /workspace|/workspace/*)
      printf '%s\n' "$host_path"
      ;;
    *)
      echo "Path is not inside the workspace: $host_path" >&2
      return 1
      ;;
  esac
}

fresh_work_dir() {
  local tag="$1"
  local dir
  dir="$(workspace_root)/benchmarks/.work/generation/${tag}"
  rm -rf "$dir"
  mkdir -p "$dir"
  printf '%s\n' "$dir"
}
