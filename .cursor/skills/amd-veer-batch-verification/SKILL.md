---
name: amd-veer-batch-verification
description: Runs batch verification for the AMD VeeR EH1 demo using bin/run_all_verification.sh. Use when the user asks to run all tests, run a verification suite, generate a combined verification summary, or execute smoke, existing, new, or all demo tests together.
---

# AMD VeeR Batch Verification

Use this skill when the user wants to run more than one VeeR EH1 verification test at once.

## Main Command

```bash
./bin/run_all_verification.sh --suite <suite>
```

Supported suites:

- `smoke`
- `existing`
- `new`
- `all`

## Recommended Usage

### Quick health check

```bash
./bin/run_all_verification.sh --suite smoke
```

### Original VeeR regression set

```bash
./bin/run_all_verification.sh --suite existing
```

### New source-program regression set

```bash
./bin/run_all_verification.sh --suite new
```

### Full demo inventory

```bash
./bin/run_all_verification.sh --suite all
```

## Output Behavior

- The script creates one artifact directory per test under `artifacts/runs/`
- It creates one batch summary under `artifacts/batches/<timestamp>-<suite>/`
- Each successful simulation run can produce its own `exec.log`
- The batch command exits non-zero if any test fails

## Important Notes

- Default behavior is hybrid:
  - legacy repo tests use the stable canned-hex path where appropriate
  - new demo source tests build from source automatically
- ICCM-dependent tests are handled by the batch runner with the right config params
- If the user wants to stop at the first failure, use:

```bash
./bin/run_all_verification.sh --suite <suite> --stop-on-fail
```

## Response Pattern

When using this skill:

1. Say which suite you are running.
2. Run `bin/run_all_verification.sh` directly.
3. Report pass/fail totals.
4. Point to the generated batch summary directory.
