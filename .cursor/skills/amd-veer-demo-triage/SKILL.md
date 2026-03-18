---
name: amd-veer-demo-triage
description: Triage the AMD VeeR EH1 demo failure using Jira-oriented artifacts and scoped cloud-agent prompts. Use when the user wants to hand off a verification failure to Jira automation, inspect the demo artifacts, or coordinate decode, LSU, IFU, and pipeline investigators.
---

# AMD VeeR Demo Triage

Use this skill after a failing demo run has generated artifacts in `artifacts/runs/`.

## Artifact Inputs

For the newest failing run, inspect:

- `summary.md`
- `jira-automation-payload.json`
- `cloud-agent-brief.md`
- `exec.log` when present
- `console.log` when present

## Agent Routing

Use the prewritten prompts in `bin/investigator-prompts/`:

- `decode-investigator.md`
- `lsu-investigator.md`
- `ifu-investigator.md`
- `pipeline-investigator.md`
- `exu-investigator.md`
- `tlu-investigator.md`
- `dbg-investigator.md`
- `dmi-investigator.md`
- `trigger-investigator.md`
- `ecc-investigator.md`
- `dma-investigator.md`
- `compress-investigator.md`

## Workflow

1. Identify the latest failing run under `artifacts/runs/`.
2. Read `summary.md` first for the top-level failure.
3. Read `jira-automation-payload.json` to understand the exact Jira handoff content.
4. Use `cloud-agent-brief.md` as the human-readable summary of what Jira automation should trigger.
5. If the user wants agent orchestration help, map the failure to the most relevant prompt files.

## Demo-Specific Guidance

- The validated live scenario is `scenario B`, which points most strongly at `design/lsu/`.
- For that path, prioritize:
  - LSU investigator first
  - Pipeline investigator second
  - Decode and IFU investigators as cross-checks

## Response Pattern

When you use this skill:

1. Name the artifact directory you are using.
2. Summarize the failure in one or two sentences.
3. List which cloud-agent prompts should be triggered and why.
4. Point to the exact artifact files that Jira automation should consume.
