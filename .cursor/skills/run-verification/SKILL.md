---
name: run-verification
description: Runs the fixed VeeR EH1 verification loop for `hello_world`, `cmark_dccm`, and `branch_stress`, creates a dated package folder with subfolders per test containing output files, and commits and pushes the artifacts. Use only when explicitly invoked for this workflow.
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

## Verification Loop

Run these three commands in order:

```bash
./bin/run_verification.sh hello_world
./bin/run_verification.sh cmark_dccm
./bin/run_verification.sh branch_stress --toolchain
```

After each run:

1. Capture the fresh artifact directory under `artifacts/runs/`.
2. Read that run's `summary.md` and `metadata.json`.
3. Copy the run's output files into `artifacts/packages/<YYYYMMDD>/<test_name>/`.
4. Record result, toolchain mode, and any failure notes.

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

After both runs complete, write an overall pass/fail markdown file at the package root:

```bash
cat > "$pkg_dir/overall.md" << 'EOF'
# VeeR Verification Loop

- Date: <YYYYMMDD>
- Overall result: <passed|failed|mixed>

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | ... | canned hex fallback | hello_world/ |
| branch_stress | ... | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- Summarize the main pass/fail outcome in 2-4 bullets.
- If a run failed, include the first useful failure clue from summary.md.
EOF
```

Replace placeholders with actual values. Overall result is `passed` if both tests passed, `failed` if any failed, `mixed` if one passed and one failed.

Resulting structure:

```
artifacts/packages/<YYYYMMDD>/
  overall.md
  hello_world/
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

## Response Pattern

When using this skill:

1. State that you are running the `hello_world` plus `branch_stress` verification loop.
2. Report both run results and the package directory `artifacts/packages/<YYYYMMDD>/` with its `overall.md` and `hello_world/`, `branch_stress/` subfolders.
3. Report whether the commit and push of artifacts succeeded or failed (and why, if it failed).
