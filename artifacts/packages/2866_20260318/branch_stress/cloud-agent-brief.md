# Cloud Agent Handoff

The verification run for `branch_stress` on target `default` finished with result `passed`.

## Artifact Directory

`/Users/sunny/Projects/amd/artifacts/runs/20260318-075033-branch_stress`

## What JIRA Automation Should Do

1. Create or update a bug with the summary from `/Users/sunny/Projects/amd/artifacts/runs/20260318-075033-branch_stress/jira-automation-payload.json`.
2. Attach the run log tail and exec trace tail.
3. Dispatch four scoped Cursor cloud agents in parallel using the prompts in `bin/investigator-prompts/`.
4. Have each agent post findings back to the Jira issue as comments.

## Suggested Agent Inputs

- Decode agent: inspect `design/dec/`
- LSU agent: inspect `design/lsu/`
- IFU agent: inspect `design/ifu/`
- Pipeline agent: inspect `design/exu/` plus cross-module handoff in `design/veer.sv`
