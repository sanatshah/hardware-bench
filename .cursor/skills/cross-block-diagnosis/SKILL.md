---
name: cross-block-diagnosis
description: Trace VeeR EH1 failures that originate in one IP block but surface in another. Use when an investigator agent suspects the root cause is not in its own block, or when the pipeline investigator needs to reconstruct a cross-module failure timeline.
---

# Cross-Block Diagnosis

Use this skill when a failure does not have an obvious single-block explanation, or when you suspect the root cause lives upstream or downstream of where the symptom appears.

## Why Cross-Block Failures Happen

VeeR EH1 is a 2-wide superscalar pipeline with tightly coupled blocks. Common patterns:

1. **Upstream produces bad data, downstream consumes it correctly** — symptom in consumer, bug in producer
2. **Flush/kill race** — `dec_tlu_flush_lower` arrives while downstream is mid-operation, leaving stale state
3. **Backpressure mismatch** — one block stalls but neighbor does not respect the stall
4. **Forwarding gap** — value produced in one block but not forwarded in time for a dependent instruction

## Reference Files

| Need | File |
|------|------|
| Inter-block signal interfaces | [references/inter-block-interfaces.md](references/inter-block-interfaces.md) |
| Step-by-step diagnosis procedure | [references/diagnosis-procedure.md](references/diagnosis-procedure.md) |
| Common bug patterns (A–E) | [references/bug-patterns.md](references/bug-patterns.md) |

## Quick Reference: Finding Cross-Block Wires

```bash
# All signals flowing between LSU and DEC
rg "^\s*\." Cores-VeeR-EH1/design/veer.sv | rg "lsu_.*dec|dec_.*lsu"

# All flush-related signals
rg "flush" Cores-VeeR-EH1/design/veer.sv

# All stall signals
rg "stall" Cores-VeeR-EH1/design/veer.sv

# Bypass/forwarding signals
rg "bypass" Cores-VeeR-EH1/design/veer.sv
```

## Reporting Cross-Block Findings

When the root cause is in a different block than your investigator scope:

1. State clearly: "The symptom appears in `<your block>`, but the root cause is in `<other block>`."
2. Name the **exact cross-block signal** that carries the bad data or missing control.
3. Identify the **investigator that should own the fix** (e.g., "The LSU investigator should examine `lsu_stbuf.sv` for the address compare logic").
4. Provide the **evidence trail**: which `exec.log` lines led you to the cross-block hypothesis and what you verified in `veer.sv`.
