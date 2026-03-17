---
name: amd-veer-single-verification
description: Runs one AMD VeeR EH1 verification test using bin/run_verification.sh. Use when the user asks to run a single verification test, execute one demo workload, rerun one failing case, or verify one named test such as hello_world, cmark_dccm, or branch_stress.
---

# AMD VeeR Single Verification

Use this skill when the user wants one VeeR EH1 verification test instead of a suite.

## Main Command

```bash
./bin/run_verification.sh <test-name> [options]
```

## Common Examples

### Baseline smoke test

```bash
./bin/run_verification.sh hello_world
```

### Rerun a named regression

```bash
./bin/run_verification.sh cmark_dccm
```

### ICCM-enabled run

```bash
./bin/run_verification.sh hello_world_iccm --conf-params "-set=iccm_enable"
```

### Build from source instead of canned hex

```bash
./bin/run_verification.sh branch_stress --toolchain
```

### Produce failure handoff artifacts

```bash
./bin/run_verification.sh cmark_dccm --emit-webhook
```

## Useful Options

- `--conf-params "<params>"` passes extra `veer.config` parameters through to the Makefile.
- `--toolchain` builds the test from source with `riscv64-unknown-elf-gcc` instead of using the canned hex path.
- `--debug` enables waveform generation.
- `--emit-webhook` posts the failure payload if `JIRA_AUTOMATION_WEBHOOK_URL` is set.

## Output Behavior

- Each run creates one artifact directory under `artifacts/runs/`
- The run writes `summary.md`, `metadata.json`, and `run.log`
- Successful runs can also produce `exec.log`, `console.log`, and `trace_port.csv`
- The command exits non-zero on failure

## Response Pattern

When using this skill:

1. Say which test you are running and note any important options.
2. Run `bin/run_verification.sh` directly.
3. Report pass/fail and the artifact directory.
4. If the run failed, point to `jira-automation-payload.json` and `cloud-agent-brief.md`.
