---
name: investigator-triage
description: Triage VeeR EH1 verification failures using Jira-oriented artifacts and scoped cloud-agent prompts. Use when the user wants to hand off a verification failure to Jira automation, inspect package artifacts, or coordinate decode, LSU, IFU, and pipeline investigators.
---

# Investigator Triage

Use this skill when artifacts are available in `artifacts/packages/[parentTaskId]/`.

## Artifact Location

Artifacts live under `artifacts/packages/[parentTaskId]/`. Each package has per-test subdirectories (e.g. `hello_world/`, `cmark_dccm/`, `branch_stress/`) plus an `overall.md` roll-up. When running analysis, use the package path as the artifact root.

## Artifact Inputs

For each failing test under the package, inspect:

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

1. Resolve the package path as `artifacts/packages/[parentTaskId]/` (e.g. `artifacts/packages/2866_20260318/`).
2. Read `overall.md` first for the package-level summary.
3. For each failing test subdirectory, read `summary.md` for the top-level failure.
4. Read `jira-automation-payload.json` to understand the exact Jira handoff content.
5. Use `cloud-agent-brief.md` as the human-readable summary of what Jira automation should trigger.
6. If the user wants agent orchestration help, map the failure to the most relevant prompt files.

## Demo-Specific Guidance

- The validated live scenario is `scenario B`, which points most strongly at `design/lsu/`.
- For that path, prioritize:
  - LSU investigator first
  - Pipeline investigator second
  - Decode and IFU investigators as cross-checks

## Response Pattern

When you use this skill:

1. Name the artifact package directory you are using (`artifacts/packages/[parentTaskId]/`).
2. Summarize the failure in one or two sentences.
3. List which cloud-agent prompts should be triggered and why.
4. Point to the exact artifact files that Jira automation should consume.
