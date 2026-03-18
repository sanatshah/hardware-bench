# Artifact Directory Structure

Each run produces a timestamped directory under `artifacts/runs/`:

```
artifacts/runs/20260317-143022-cmark_dccm/
├── metadata.json                  # Machine-readable run metadata
├── summary.md                     # Human-readable pass/fail summary
├── run.log                        # Full stdout/stderr from the make+sim run
├── jira-automation-payload.json   # Payload for Jira webhook automation
├── cloud-agent-brief.md           # Handoff summary for cloud agents
├── exec.log                       # Instruction retirement trace (if sim ran)
├── console.log                    # Testbench UART / printf output (if any)
└── trace_port.csv                 # Cycle-accurate trace port dump (if any)
```

Not all files are present in every run. `exec.log` only exists if the simulation executed at least one instruction. `console.log` and `trace_port.csv` are optional.

## metadata.json

Machine-readable version of the run configuration:

```json
{
  "test": "cmark_dccm",
  "target": "default",
  "snapshot": "default",
  "conf_params": "",
  "used_toolchain": false,
  "debug": false,
  "exit_code": 1,
  "result": "failed"
}
```

Key fields:
- `result`: `"passed"` or `"failed"`
- `exit_code`: the raw make/sim exit code (non-zero = something broke)
- `used_toolchain`: whether the test was compiled from source or used canned hex
- `conf_params`: any non-default VeeR configuration
