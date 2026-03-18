# The VeeR Inter-Block Interfaces

All cross-block signals are connected in `Cores-VeeR-EH1/design/veer.sv`. The key interfaces:

## IFU → DEC

- Fetched instruction words and alignment info
- Branch prediction packets (`predict_pkt_t`)
- Fetch valid and error signals

## DEC → EXU

- Decoded operands and control signals for both issue slots (i0, i1)
- Immediate values, ALU/mul/div selects
- Bypass enable signals

## DEC → LSU

- Load/store packets (`lsu_pkt_t`) with address and control
- Store data
- DMA stall signals

## EXU → DEC (writeback)

- ALU, mul, div results for GPR writeback
- Branch resolution (taken/not-taken, target)

## LSU → DEC (writeback)

- Load data for GPR writeback
- Store commit confirmation
- Bus error signals

## DEC/TLU → all blocks (flush)

- `dec_tlu_flush_lower`: pipeline kill on trap or misprediction
- `dec_tlu_i0_kill_writeb` / `dec_tlu_i1_kill_writeb`: slot-specific kills
- Flush scope affects IFU redirect, EXU result discard, LSU transaction cancel

## DMA ↔ LSU / IFU

- `dma_dccm_stall_any` / `dma_iccm_stall_any`: DMA backpressure
- `dma_mem_addr`, `dma_mem_wdata`: DMA memory access
- `dbg_dma_bubble` / `dma_dbg_ready`: debug coordination
