---
name: run-batch-verification
description: Runs batch verification for the AMD VeeR EH1 demo by invoking the single-verification-runner subagent for each test in a suite. Use when the user asks to run all tests, run a verification suite, generate a combined verification summary, or execute smoke, existing, new, or all demo tests together.
---

# Run Batch Verification

Use this skill when the user wants to run more than one VeeR EH1 verification test. **Delegate each test to the `single-verification-runner` subagent** instead of running `bin/run_all_verification.sh`.

## Workflow

1. Identify the suite from the user's request: `smoke`, `existing`, `new`, or `all`. Default to `all` if unspecified.
2. For each test in the suite, **invoke the `single-verification-runner` subagent** with the test name and options below.
3. Pass through any user options: `--toolchain`, `--emit-webhook`, `--stop-on-fail`.
4. Aggregate results and report pass/fail totals.
5. Create or update a batch summary under `artifacts/batches/<timestamp>-<suite>/`.

## Suite Definitions

### smoke

| Test | Options |
|------|---------|
| `hello_world` | (canned hex) |
| `branch_stress` | `--toolchain` |
| `csr_smoke` | `--toolchain` |
| `hello_world_dccm` | (canned hex) |

### existing

| Test | Options |
|------|---------|
| `hello_world` | (canned hex) |
| `hello_world_dccm` | (canned hex) |
| `hello_world_iccm` | `--conf-params "-set=iccm_enable"` |
| `cmark` | (canned hex) |
| `cmark_dccm` | (canned hex) |
| `cmark_iccm` | `--conf-params "-set=iccm_enable"` |
| `dhry` | (canned hex) |

### new

| Test | Options |
|------|---------|
| `branch_stress` | `--toolchain` |
| `load_store_alias` | `--toolchain` |
| `byte_lane_walk` | `--toolchain` |
| `memcpy_dccm` | `--toolchain` |
| `csr_smoke` | `--toolchain` |
| `counter_smoke` | `--toolchain` |
| `mul_div_stress` | `--toolchain` |
| `pipeline_hazard` | `--toolchain` |
| `stack_walk` | `--toolchain` |
| `crc_walk` | `--toolchain` |

### all

All tests from `existing` plus all tests from `new`.

## Per-Test Invocation

For each test, invoke the **single-verification-runner** subagent with:

- Test name
- `--conf-params` when the test requires it (e.g. ICCM tests)
- `--toolchain` when the test is a source test, or when the user passed `--toolchain`
- `--emit-webhook` when the user passed `--emit-webhook`

If `--stop-on-fail` was requested and a test fails, stop the batch and report the failure.

## Output

- Each subagent run creates artifacts under `artifacts/runs/<test-name>-<timestamp>/`
- Create a batch summary at `artifacts/batches/<timestamp>-<suite>/summary.md` with a results table
- Optionally write `artifacts/batches/<timestamp>-<suite>/results.json` with structured results

## Response Pattern

1. State which suite you are running.
2. For each test, invoke the **single-verification-runner** subagent.
3. Report pass/fail totals.
4. Point to the batch summary directory.
