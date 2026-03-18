---
name: exec-log-analysis
description: Parse and navigate VeeR EH1 exec.log to find the first point of divergence in a failing verification run. Use when an investigator agent needs to locate the first incorrect PC, trap, writeback, or instruction retirement in exec.log.
---

# Exec Log Analysis

Use this skill to find the first point of failure in a VeeR EH1 `exec.log` trace.

## Exec Log Format

Each line in `exec.log` records one retired instruction. The columns are:

```
<cycle> <retire-count> <PC> <opcode-hex> <disassembly> [<writeback-reg>=<value>]
```

Example lines:

```
   212  0 80000040 00100093 addi    x1,  x0, 0x001     x1  = 0x00000001
   213  0 80000044 00200113 addi    x2,  x0, 0x002     x2  = 0x00000002
   220  0 80000048 002081b3 add     x3,  x1, x2        x3  = 0x00000003
```

- **Cycle**: simulation clock cycle (left column)
- **Retire count**: which issue slot retired (0 = i0, 1 = i1)
- **PC**: program counter for the retired instruction
- **Opcode hex**: raw 32-bit instruction encoding
- **Disassembly**: human-readable mnemonic and operands
- **Writeback**: `<rd> = <value>` when the instruction writes a GPR

## Step-by-Step Analysis Procedure

### 1. Find the end state

Read the last 30-50 lines of `exec.log`. Look for:

- A repeating PC pattern (infinite loop)
- A trap or exception entry (PC jumps to trap vector, often `0x80000004` or similar)
- An abrupt stop (simulation timeout with no further retirement)
- A `TEST_PASSED` or `_finish` marker in the disassembly

### 2. Identify the first anomaly

Work backwards from the end to find the earliest incorrect behavior:

- **Wrong writeback value**: a register gets a value that is inconsistent with its operands. For example, `add x3, x1, x2` writing a value that is not `x1 + x2` given recent writes.
- **Unexpected PC jump**: the PC sequence breaks in a way not explained by a branch/jump in the preceding instruction.
- **Missing retirement**: a large cycle gap between consecutive retirements (could indicate a pipeline stall or hang).
- **Spurious trap**: an exception vector entry where the preceding instruction should not have trapped.

### 3. Narrow the window

Once you have a candidate bad instruction:

1. Note the **cycle number** and **PC**.
2. Read 10-20 lines before it to establish the expected register state.
3. Check whether the bad value could be explained by a forwarding/bypass issue (value from a nearby prior instruction that was not forwarded correctly).
4. Check whether the bad PC could be explained by a branch misprediction or flush (look for branch instructions 1-3 lines before the anomaly).

### 4. Classify the failure

Map the anomaly to an IP block:

| Symptom | Primary block | Investigator |
|---|---|---|
| Wrong ALU/mul/div result | `design/exu/` | exu-investigator |
| Wrong load data | `design/lsu/` | lsu-investigator |
| Store data not visible to later load | `design/lsu/` | lsu-investigator |
| Bad branch target or infinite loop | `design/ifu/` | ifu-investigator |
| Wrong instruction decoded | `design/dec/` | decode-investigator |
| Spurious or missing trap | `design/dec/dec_tlu_ctl.sv` | tlu-investigator |
| Data corruption with ECC patterns | `design/lsu/lsu_ecc.sv` | ecc-investigator |
| Failure during debug halt/resume | `design/dbg/` | dbg-investigator |
| Wrong compressed instruction expansion | `design/ifu/ifu_compress_ctl.sv` | compress-investigator |

### 5. Report format

When reporting your exec.log finding, always include:

1. The **first bad cycle and PC** (e.g., "cycle 342, PC 0x80000078")
2. The **expected vs. actual** behavior at that point
3. The **preceding 3-5 instructions** that set up the context
4. Your **classification** of which IP block owns the root cause

## Searching Large Exec Logs

For large traces, use targeted searches instead of reading the entire file:

- Search for the test's known-good completion marker (e.g., `_finish`, `HALT`, `tohost`)
- Search for trap vector addresses to find unexpected exceptions
- Search for a specific register of interest (e.g., `x3  =`) to track value evolution
- If the log ends abruptly, the last 50 lines are the most informative window

## Common Pitfalls

- Dual-issue retirement means two instructions can retire in the same cycle. When slot 1 (`retire-count = 1`) shows bad data, the slot 0 instruction in the same cycle may be the actual cause.
- Branch instructions do not always show writeback. Track PC flow, not just register values, to detect mispredictions.
- A correct-looking instruction can still be wrong if it reads a stale register value from a prior forwarding failure.
