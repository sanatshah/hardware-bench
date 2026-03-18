---
name: rtl-navigation
description: Navigate the VeeR EH1 RTL hierarchy, understand module boundaries, signal naming conventions, and key data types. Use when an investigator agent needs to find, read, or trace signals through the RTL source in Cores-VeeR-EH1/design/.
---

# RTL Navigation

Use this skill to efficiently navigate the VeeR EH1 RTL codebase when investigating a verification failure.

## Quick Start

1. **Locate the block**: Use the directory layout in [references/directory-layout.md](references/directory-layout.md) to find the relevant module.
2. **Understand types and signals**: See [references/types-and-signals.md](references/types-and-signals.md) for packed structs, naming conventions, and pipeline stages.
3. **Trace signals**: Follow the procedure in [references/tracing-guide.md](references/tracing-guide.md) to find assignments, port connections, and cross-block wires.

## Essential Paths

- **Top-level**: `Cores-VeeR-EH1/design/veer.sv` — all block instantiations and cross-block connections
- **Types**: `Cores-VeeR-EH1/design/include/veer_types.sv` — packed structs for inter-block ports
- **Cross-block wires**: Search `veer.sv` for `.<signal_name>(` to find driver and consumer

## When to Read Reference Files

| Need | File |
|------|------|
| Find which module owns a function | [directory-layout.md](references/directory-layout.md) |
| Decode signal suffixes or struct fields | [types-and-signals.md](references/types-and-signals.md) |
| Trace a signal through the design | [tracing-guide.md](references/tracing-guide.md) |
| Bug-hunting checklist | [tracing-guide.md](references/tracing-guide.md) |
