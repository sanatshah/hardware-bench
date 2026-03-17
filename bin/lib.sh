#!/usr/bin/env bash
set -euo pipefail

workspace_root() {
  cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd
}

repo_root() {
  printf '%s\n' "$(workspace_root)/Cores-VeeR-EH1"
}

service_name() {
  printf '%s\n' "veer-dev"
}

artifact_root() {
  printf '%s\n' "$(workspace_root)/artifacts"
}

timestamp() {
  date +"%Y%m%d-%H%M%S"
}

require_cmd() {
  local cmd="$1"
  command -v "$cmd" >/dev/null 2>&1 || {
    echo "Missing required command: $cmd" >&2
    exit 1
  }
}

ensure_repo_present() {
  [[ -d "$(repo_root)" ]] || {
    echo "Expected repo at $(repo_root)" >&2
    exit 1
  }
}

ensure_container() {
  require_cmd docker
  ensure_repo_present
  (
    cd "$(workspace_root)"
    docker compose up -d --build "$(service_name)" >/dev/null
  )
}

compose_exec() {
  (
    cd "$(workspace_root)"
    docker compose exec -T "$(service_name)" bash -lc "$1"
  )
}

fresh_run_dir() {
  local test_name="$1"
  local run_dir
  run_dir="$(artifact_root)/runs/$(timestamp)-${test_name}"
  mkdir -p "$run_dir"
  printf '%s\n' "$run_dir"
}
