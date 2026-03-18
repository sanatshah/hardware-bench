# Key Types and Signal Naming

## Key Types (from `veer_types.sv`)

These packed structs appear on inter-block ports. Know them to read signal bundles:

| Type | Purpose |
|---|---|
| `inst_t` | Enum: instruction class (ALU, LOAD, STORE, MUL, CONDBR, JAL, etc.) |
| `trace_pkt_t` | Trace port: valid, insn, address, exception, ecause, interrupt, tval |
| `load_cam_pkt_t` | Non-blocking load CAM entry: valid, wb, tag, rd |
| `reg_pkt_t` | GPR scoreboard: valid, waddr |
| `br_pkt_t` | Branch packet: valid, hist, br_error, bank, way, toffset |
| `br_tlu_pkt_t` | Branch commit feedback: valid, hist, taken, way |
| `predict_pkt_t` | Prediction result from BP to IFC |
| `trigger_pkt_t` | Trigger configuration: select, match, store, load, execute, m |
| `lsu_pkt_t` | LSU control: valid, load, store, half, word, dma, fast_int, by, unsign |
| `mul_pkt_t` | Multiplier control: valid, rs1_sign, rs2_sign, low |

## Signal Naming Conventions

VeeR uses a consistent naming scheme:

- **`i0_` / `i1_`** prefix: issue slot 0 or 1 (VeeR is 2-wide superscalar)
- **`_d` / `_e1` / `_e2` / `_e3` / `_e4` / `_dc1`...`_dc5` / `_wb`**: pipeline stage suffix
- **`_r`**: registered (flopped) version of a signal
- **`_in`**: combinational input to a flop
- **`_ns`**: next-state (before clock edge)
- **`_ff`**: flip-flop output
- **`_raw`**: pre-gating or pre-masking version
- **`dec_` / `exu_` / `lsu_` / `ifu_`**: block ownership prefix on cross-block wires
- **`_valid`**: transaction/instruction is active
- **`_error`**: error condition flag
- **`_flush_lower`**: pipeline kill from commit/trap
- **`_stall`**: backpressure signal

## Pipeline Stages

The VeeR EH1 pipeline (simplified):

```
IFU  →  DEC(D)  →  EXU(E1)  →  EXU(E2/E3/E4)  →  WB/Commit
                →  LSU(DC1)  →  LSU(DC2/DC3)  →  LSU(DC4/DC5)  →  WB
```

- **D**: decode + register read
- **E1-E4**: execute stages (ALU in E1, mul/div multicycle)
- **DC1-DC5**: load/store pipeline (address in DC1, data in DC3, commit DC4-DC5)
- **WB**: writeback to GPR file
