# AMD Hardware Verification Demo Runbook

This demo uses the CHIPS Alliance VeeR EH1 core to tell an AMD-style verification story:

1. run verification locally in Docker
2. inject a realistic RTL bug
3. capture artifacts for Jira
4. let Jira automation fan the failure out to Cursor cloud agents
5. fix the root cause and re-run verification

## Demo Setup

From the workspace root:

```bash
docker compose up -d --build veer-dev
./bin/run_verification.sh hello_world
```

Optional Jira automation hookup:

```bash
export JIRA_AUTOMATION_WEBHOOK_URL="https://your-automation-webhook"
export JIRA_PROJECT_KEY="HWV"
export JIRA_ISSUE_TYPE="Bug"
```

## Talking Track

### Act 1: Codebase Understanding

Prompt Cursor with:

```text
Explain the VeeR EH1 pipeline and how IFU, DEC, EXU, and LSU interact on a load instruction.
```

What to say:

- AMD’s bottleneck is not just test authoring. It is understanding how failures cross IP boundaries.
- Cursor is useful before a failure even happens because it can traverse a large RTL codebase quickly.

### Act 2: Clean Baseline

Run:

```bash
./bin/run_verification.sh hello_world
./bin/run_verification.sh cmark
```

What to show:

- `hello_world` proves the environment is healthy.
- `cmark` shows a more workload-like run.
- Artifacts are written into `artifacts/runs/`.

What to say:

- The wrapper uses Docker for reproducibility.
- By default it can use canned hex files, so the demo is resilient even if the toolchain changes.

### Act 3: Inject a Realistic Bug

Run:

```bash
./bin/inject_bug.sh --scenario B
./bin/run_verification.sh cmark_dccm --emit-webhook
```

What to show:

- `scenario B` injects a store-buffer forwarding bug in `design/lsu/lsu_stbuf.sv`.
- The run fails and emits:
  - `summary.md`
  - `jira-automation-payload.json`
  - `cloud-agent-brief.md`
- The wrapper treats workload-level validation failures as failures even if the RTL testbench still prints `TEST_PASSED`.

What to say:

- This is the handoff point from local verification to Jira-centered triage.
- Instead of one engineer spelunking manually, the failure context is structured for automation.

### Act 4: Jira Automation to Cloud Agents

What Jira automation should do:

1. Create or update a bug using `jira-automation-payload.json`.
2. Trigger four Cursor cloud agents with the prompts in `bin/investigator-prompts/`.
3. Pass the Jira issue key, cloud ID, and artifact path to each agent.
4. Collect comments from:
   - decode investigator
   - lsu investigator
   - ifu investigator
   - pipeline investigator

What to say:

- This mirrors AMD’s world better than a single chat session.
- The point is parallel narrowing of the search space across IP boundaries.
- Jira stays the system of record while agents become specialist debuggers.

### Act 5: Fix and Re-Verify

Revert or patch the bug:

```bash
./bin/inject_bug.sh --revert
./bin/run_verification.sh cmark_dccm
```

What to say:

- Once the likely fix is known, the loop becomes short: patch, rerun, confirm.
- This is how AI helps with long verification iteration cycles.

## Recommended Demo Scenario

Use `scenario B` for the live demo.

Why:

- It produces a real workload-correctness failure on `cmark_dccm`.
- It maps directly to AMD’s memory-system and coherency-adjacent debugging story.
- The failure still crosses boundaries, so the parallel agent story remains strong.

## Additional Scenarios

- `scenario A`: decode-side blocking bug in `design/dec/dec_decode_ctl.sv`
- `scenario C`: branch target update bug in `design/ifu/ifu_bp_ctl.sv`

Use these as backup or follow-up scenarios if AMD wants a decode-side or compile/elaboration-side example.

## Fallback Plan

If the first Docker build is slow:

- start the container before the meeting
- run `./bin/run_verification.sh hello_world` once to warm the Verilator build

If the toolchain causes friction:

- stay in canned-hex mode, which is the default

If the Jira webhook is unavailable:

- open the generated `summary.md` and `jira-automation-payload.json`
- explain that these are the exact artifacts your Jira automation would consume

## Useful Files

- `Dockerfile`
- `docker-compose.yml`
- `bin/inject_bug.sh`
- `bin/run_verification.sh`
- `.cursor/rules/hw-verification-agent.mdc`
- `bin/investigator-prompts/`
