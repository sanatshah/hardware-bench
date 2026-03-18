# Common Cross-Block Bug Patterns

## Pattern A: Store-to-load forwarding failure (LSU ↔ DEC)

- **Symptom**: load returns stale data instead of recently stored value
- **Root cause**: store buffer compare logic in `lsu_stbuf.sv` fails to match the address
- **Cross-block aspect**: DEC issued the load before the store committed, relying on forwarding

## Pattern B: Branch misprediction cleanup (IFU ↔ DEC ↔ EXU)

- **Symptom**: wrong instructions execute after a branch
- **Root cause**: IFU redirect happens too late or BTB target is wrong
- **Cross-block aspect**: DEC already issued instructions from the wrong path; EXU results must be killed

## Pattern C: Flush vs. LSU in-flight transaction (TLU ↔ LSU)

- **Symptom**: a bus transaction completes after a flush, writing back stale data
- **Root cause**: LSU bus buffer does not cancel the pending transaction on flush
- **Cross-block aspect**: TLU issues the flush, but LSU's bus interface ignores it

## Pattern D: DMA stall coordination (DMA ↔ LSU ↔ IFU)

- **Symptom**: core stalls indefinitely or DMA corrupts DCCM/ICCM
- **Root cause**: DMA stall signal deasserts while LSU or IFU is mid-access
- **Cross-block aspect**: `dma_ctrl.sv` and `lsu_dccm_ctl.sv` disagree on stall timing

## Pattern E: Dual-issue decode asymmetry (DEC ↔ EXU)

- **Symptom**: i1 slot produces wrong result when i0 has a specific instruction type
- **Root cause**: decode gating in `dec_decode_ctl.sv` blocks i1 incorrectly (or fails to block it)
- **Cross-block aspect**: EXU sees a valid i1 that should have been squashed
