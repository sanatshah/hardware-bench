# Reading Order

Always read artifacts in this order:

## 1. summary.md (read first)

Gives you the one-screen overview:

- Test name, target, snapshot, config params
- Pass/fail result
- Tail of the run output (last ~40 lines of `run.log`)
- Tail of the exec trace (last ~30 lines of `exec.log`, only on failure)

This tells you immediately whether the failure is a build/elaboration error, a simulation timeout, or a functional mismatch.

## 2. metadata.json

See [artifact-structure.md](artifact-structure.md) for the schema.

## 3. jira-automation-payload.json

Contains the structured payload that would be sent to Jira automation. Includes:

- Truncated `runLog` (last ~12,000 chars of `run.log`)
- Truncated `execLogTail` (last ~12,000 chars of `exec.log`)
- Truncated `consoleLogTail` (last ~4,000 chars of `console.log`)
- `artifactDir`: path to the full artifact directory

This is the richest single file for understanding the failure context without reading full logs.

## 4. exec.log (the main investigation artifact)

The instruction retirement trace. See the **exec-log-analysis** skill for detailed parsing guidance.

For quick triage:
- Read the **last 50 lines** to see what was happening when the sim stopped
- Search for **trap vector addresses** (e.g., `80000004`, `80000008`) to find unexpected exceptions
- Search for **repeating PCs** to identify infinite loops

## 5. console.log

Testbench output from `$write` / printf calls. Useful for:
- Seeing test-level pass/fail messages (`TEST_PASSED`, `FAILED`)
- Memory dump output or self-check results
- The test's own diagnostic messages

## 6. run.log

The raw build + simulation output. Check this when:
- The failure is a **build error** (compilation or elaboration failed before simulation)
- The sim exited with an unexpected signal
- You need to see Verilator warnings or linting messages

## 7. trace_port.csv

Cycle-accurate trace from the `trace_rv_i_*` ports. Columns typically include valid, PC, instruction, exception, ecause. Useful when you need to:
- Correlate retirement events with exact cycle numbers
- See exception causes that `exec.log` does not show directly

## 8. cloud-agent-brief.md

The handoff document describing what Jira automation should do. Read this to understand the intended agent dispatch plan — which investigator prompts should be triggered and with what inputs.
