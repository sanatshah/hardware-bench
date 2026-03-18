---
name: run-verification
description: Runs the fixed VeeR EH1 verification loop for `hello_world`, `cmark_dccm`, and `branch_stress` in parallel, creates a dated package folder with subfolders per test containing output files, and commits and pushes the artifacts. Use only when explicitly invoked for this workflow.
---

# VeeR Verification Loop

Use this skill only when the user explicitly wants the three-program verification loop.

## Workspace Assumptions

- Repo root: `.`
- Verification wrapper: `bin/run_verification.sh`
- Run artifacts: `artifacts/runs/`
- Package output: `artifacts/packages/`

## Cleanup Before Run

Before running verification, remove old run artifacts so the new runs produce fresh output in a clean directory:

```bash
rm -rf artifacts/runs/*
```

Run this once at the start of the loop, before the first `run_verification.sh` invocation.

## Verification Loop (Parallel)

Launch all three verifications **in parallel** using the `single-verification-runner` subagent. Issue all three Task tool calls in a single message so they execute concurrently:

| Subagent | Test name | Extra flags |
| --- | --- | --- |
| 1 | `hello_world` | _(none)_ |
| 2 | `cmark_dccm` | _(none)_ |
| 3 | `branch_stress` | `--toolchain` |

Each Task call should use `subagent_type: "single-verification-runner"` and instruct the subagent to run `./bin/run_verification.sh <test_name> [flags]`, then return the run directory path, result (`passed`/`failed`), and any failure summary.

Wait for all three subagents to finish before proceeding to packaging.

After **all** runs complete:

1. Read each run's `summary.md` and `metadata.json` from the artifact directories under `artifacts/runs/`.
2. Copy each run's output files into `artifacts/packages/<YYYYMMDD>/<test_name>/`.
3. Record result, toolchain mode, and any failure notes for the overall summary.

Do not stop after the first failure unless the user explicitly asks.

## Packaging

Create a dated package directory with subfolders per test:

```bash
pkg_dir="artifacts/packages/<YYYYMMDD>"
mkdir -p "$pkg_dir/hello_world" "$pkg_dir/cmark_dccm" "$pkg_dir/branch_stress"
```

Copy each run's output files into the corresponding subfolder:

```bash
# After hello_world run
cp -r "$run_dir"/* "$pkg_dir/hello_world/"

# After cmark_dccm run
cp -r "$run_dir"/* "$pkg_dir/cmark_dccm/"

# After branch_stress run
cp -r "$run_dir"/* "$pkg_dir/branch_stress/"
```

After all three runs complete, write an overall pass/fail markdown file at the package root:

```bash
cat > "$pkg_dir/overall.md" << 'EOF'
# VeeR Verification Loop

- Date: <YYYYMMDD>
- Overall result: <passed|failed|mixed>

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | ... | canned hex fallback | hello_world/ |
| cmark_dccm | ... | canned hex fallback | cmark_dccm/ |
| branch_stress | ... | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- Summarize the main pass/fail outcome in 2-4 bullets.
- If a run failed, include the first useful failure clue from summary.md.
EOF
```

Replace placeholders with actual values. Overall result is `passed` if all tests passed, `failed` if all failed, `mixed` if some passed and some failed.

Resulting structure:

```
artifacts/packages/<YYYYMMDD>/
  overall.md
  hello_world/
    run.log, metadata.json, summary.md, exec.log, console.log, trace_port.csv, ...
  cmark_dccm/
    run.log, metadata.json, summary.md, exec.log, console.log, trace_port.csv, ...
  branch_stress/
    run.log, metadata.json, summary.md, exec.log, console.log, trace_port.csv, ...
```

Keep the original artifact directories in `artifacts/runs/` in place.

## Commit and Push Artifacts

After packaging is complete, commit and push the artifacts. The `artifacts/` directory may be in `.gitignore`; use `git add -f` to include it:

```bash
git add -f artifacts/packages/<YYYYMMDD>/
git add -f artifacts/runs/
git status   # verify staged files
git commit -m "VeeR verification artifacts: <YYYYMMDD>"
git push
```

If the directory is not a git repository, or if `git add`/`git commit`/`git push` fails (e.g. no remote configured, permission denied), report the error and continue. Do not block the rest of the loop on commit/push success.

## Final Notion Status Update

After all verification runs, packaging, and any commit/push attempt are complete, update the linked Notion task status as the final step.

Use this only when the workflow includes a Notion task page ID or URL. If no Notion task was provided, skip this step.

- If any verification failed, set `Status` to `Failed`.
- If all verifications passed, set `Status` to `Passed`.

```bash
CallMcpTool: plugin-notion-workspace-notion / notion-update-page
  { "page_id": "<id>", "command": "update_properties", "properties": { "Status": "Failed" } }
```

Treat the Notion update as non-blocking: if it fails, report the error after the rest of the workflow results.

## Response Pattern

When using this skill:

1. State that you are running the `hello_world`, `cmark_dccm`, and `branch_stress` verification loop **in parallel**.
2. Launch all three `single-verification-runner` subagents in a single message, then wait for all to return.
3. Report all three run results and the package directory `artifacts/packages/<YYYYMMDD>/` with its `overall.md` and `hello_world/`, `cmark_dccm/`, `branch_stress/` subfolders.
4. Report whether the commit and push of artifacts succeeded or failed (and why, if it failed).
5. Report whether the final Notion task status update succeeded or failed, if a Notion task was provided.
