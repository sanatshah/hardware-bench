#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)/bin/lib.sh"

emit_response() {
  local permission="$1"
  local user_message="${2:-}"
  local agent_message="${3:-}"

  PERMISSION="$permission" USER_MESSAGE="$user_message" AGENT_MESSAGE="$agent_message" python3 - <<'PY'
import json
import os

response = {"permission": os.environ["PERMISSION"]}
if os.environ.get("USER_MESSAGE"):
    response["user_message"] = os.environ["USER_MESSAGE"]
if os.environ.get("AGENT_MESSAGE"):
    response["agent_message"] = os.environ["AGENT_MESSAGE"]
print(json.dumps(response))
PY
}

container_running() {
  local container_id

  container_id="$(
    cd "$(workspace_root)"
    docker compose ps -q "$(service_name)" 2>/dev/null || true
  )"

  [[ -n "$container_id" ]] || return 1
  [[ "$(docker inspect -f '{{.State.Running}}' "$container_id" 2>/dev/null || true)" == "true" ]]
}

payload="$(</dev/stdin)"

command="$(
  PAYLOAD="$payload" python3 - <<'PY'
import json
import os
import sys

payload = os.environ.get("PAYLOAD", "")
if not payload:
    sys.exit(0)

try:
    data = json.loads(payload)
except json.JSONDecodeError:
    sys.exit(0)

print(data.get("command", ""))
PY
)"

if [[ -z "$command" ]]; then
  emit_response "allow"
  exit 0
fi

if ! command -v docker >/dev/null 2>&1; then
  emit_response \
    "deny" \
    "Docker is required before running verification, but it is not installed or not on PATH." \
    "Block this verification command until Docker is available, because the VeeR flow runs inside the veer-dev compose service."
  exit 0
fi

if container_running; then
  emit_response "allow"
  exit 0
fi

if ensure_container >/dev/null 2>&1; then
  emit_response \
    "allow" \
    "Started the veer-dev Docker service before verification." \
    "The veer-dev container was not running, so the hook started it before executing the verification command."
  exit 0
fi

emit_response \
  "deny" \
  "Unable to start the veer-dev Docker service automatically. Check Docker Desktop and try again." \
  "Block this verification command because the hook could not start the veer-dev compose service."
