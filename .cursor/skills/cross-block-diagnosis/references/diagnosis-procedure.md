# Cross-Block Diagnosis Procedure

## Step 1: Establish the symptom block

From `exec.log` analysis, identify where the symptom appears:

| Symptom | Apparent block |
|---|---|
| Wrong register value after ALU op | EXU |
| Wrong register value after load | LSU |
| Wrong PC / infinite loop | IFU |
| Unexpected trap / wrong exception | DEC/TLU |
| Instruction decoded incorrectly | DEC |

## Step 2: Check whether the apparent block is truly at fault

Ask these questions:

- **Were the inputs to this block correct?** If the block received a wrong operand or address, the bug is upstream.
- **Was there a concurrent flush?** Search `exec.log` for a trap or branch misprediction within 1-3 cycles of the anomaly. If so, the flush path may be the real issue.
- **Was there a stall in the preceding cycles?** A large cycle gap in `exec.log` before the bad instruction suggests a stall that may have corrupted pipeline state.
- **Is the dual-issue slot relevant?** If the bad instruction was in slot i1 and a related instruction was in slot i0, check whether the i0/i1 interaction is handled correctly.

## Step 3: Trace the data path through `veer.sv`

1. Identify the **signal carrying the bad data** (e.g., `lsu_result_dc3` for a bad load result).
2. Search `veer.sv` for the wire connecting the producer to the consumer.
3. Check whether any **gating or muxing** on that wire could explain the bad value.
4. If the wire is correct at the producer, the bug is in the consumer. If the wire is already wrong, follow it upstream.

## Step 4: Check the flush/kill path

The most common cross-block bugs involve flush timing:

1. Search for `dec_tlu_flush_lower` in the suspected modules.
2. Verify that the flush kills the correct pipeline stages — not too early (drops a valid instruction) and not too late (lets a stale result through).
3. Check `exu_flush_final` and `dec_tlu_flush_lower_wb` — these are the write-back-stage flush signals that must prevent stale commits.

## Step 5: Check forwarding/bypass paths

If the bad value looks like a stale register read:

1. Identify the producing instruction (the one that should have provided the forwarded value).
2. Check whether the bypass path from the producer's pipeline stage to the consumer's read stage is enabled.
3. In `dec_decode_ctl.sv`, check the `i0_rs*_bypass_en` and `i1_rs*_bypass_en` signals.
4. In `exu.sv`, verify the bypass mux selects.
