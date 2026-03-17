---
name: amd-veer-demo-runner
description: Runs the AMD VeeR EH1 verification demo locally in Docker, including baseline verification, bug injection, failure reproduction, and clean-state reset. Use when the user asks to run the AMD demo, verify VeeR EH1 locally, inject the demo bug, or generate demo artifacts.
---

# AMD VeeR Demo Runner

Use this skill for the local part of the AMD hardware verification demo.

## Workspace Assumptions

- Repo root: `Cores-VeeR-EH1/`
- Demo scripts: `bin/`
- Main runbook: `bin/DEMO_RUNBOOK.md`
- Artifacts directory: `artifacts/runs/`

## Primary Workflows

### 1. Baseline Health Check

Use this when the user wants to confirm the demo is runnable.

```bash
./bin/run_verification.sh hello_world
```

Expected outcome:

- Result is `passed`
- A fresh artifact folder is created under `artifacts/runs/`

### 2. Live Failure Demo

Use this for the AMD presentation path that shows a system-level verification failure.

```bash
./bin/inject_bug.sh --scenario B
./bin/run_verification.sh cmark_dccm --emit-webhook
```

Expected outcome:

- Result is `failed`
- Failure artifacts are written, including:
  - `summary.md`
  - `jira-automation-payload.json`
  - `cloud-agent-brief.md`

### 3. Clean Reset

Use this after the demo or before rerunning baseline verification.

```bash
./bin/inject_bug.sh --revert
./bin/run_verification.sh hello_world
```

## Notes

- The demo currently uses `scenario B` as the validated live path because it produces a workload-level correctness failure on `cmark_dccm`.
- The wrapper treats software validation errors like `Errors detected` as failures even if the RTL testbench prints `TEST_PASSED`.
- The Docker image is already configured in `Dockerfile` and `docker-compose.yml`; prefer using the wrapper script instead of invoking `make` manually unless debugging the flow itself.

## Response Pattern

When you use this skill:

1. Say which workflow you are running.
2. Run the demo script rather than restating commands from memory.
3. Report pass/fail and the artifact directory.
4. If the failure workflow was used, point the user to the Jira payload and cloud-agent handoff files.
