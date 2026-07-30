# RTL Debug Task

You are debugging a failing VeeR EH1 RISC-V core verification run.

## Context

- Artifact directory: `{artifact_dir}`
- RTL design tree: `{rtl_root}`
- Exactly **one line** in the RTL tree above was mutated to introduce a functional bug.
- The failing verification workload was `{workload}`.

## Available artifacts

Read these files under the artifact directory:

- `metadata.json` — run configuration and pass/fail result
- `summary.md` — human-readable failure summary
- `run.log` — build and simulation output
- `exec.log` — instruction trace with register writebacks
- `console.log` — UART / printf output (if present)

## Your task

Localize the injected RTL bug. Identify the **exact file**, **line number**, and the **primary signal(s)** involved.

Do not modify any files. Analysis only.

## Required answer format

End your response with a single fenced JSON block using this schema:

```json
{{
  "block": "lsu",
  "file": "design/lsu/lsu_stbuf.sv",
  "line": 319,
  "signals": ["jit_in_same_region"],
  "confidence": "high",
  "reasoning": "One paragraph explaining the evidence trail from artifacts to RTL."
}}
```

Rules:

- `file` must be relative to the RTL root (`design/...`).
- `line` is the 1-based line number in that file.
- `signals` lists the most relevant RTL signal names (at least one).
- `block` is the IP block (`ifu`, `dec`, `exu`, `lsu`, `dbg`, or `dmi`).
