# VeeR EH1 Directory Layout

```
Cores-VeeR-EH1/design/
├── veer.sv                  # Top-level core: instantiates all blocks
├── veer_wrapper.sv          # Wrapper with AXI/AHB interfaces
├── mem.sv                   # Memory subsystem instantiation
├── pic_ctrl.sv              # Programmable interrupt controller
├── dma_ctrl.sv              # DMA controller (DCCM/ICCM access)
├── include/
│   └── veer_types.sv        # Packed structs, enums, typedefs
├── ifu/                     # Instruction Fetch Unit
│   ├── ifu.sv               # IFU top
│   ├── ifu_ifc_ctl.sv       # Fetch control (next-PC, redirect)
│   ├── ifu_bp_ctl.sv        # Branch predictor (BTB, BHT, RAS)
│   ├── ifu_aln_ctl.sv       # Alignment buffer (16b/32b packing)
│   ├── ifu_compress_ctl.sv  # RVC 16b→32b expansion
│   ├── ifu_mem_ctl.sv       # I-cache / ICCM control
│   ├── ifu_ic_mem.sv        # I-cache memory arrays
│   └── ifu_iccm_mem.sv      # ICCM memory arrays
├── dec/                     # Decode, GPR, TLU, Triggers
│   ├── dec.sv               # Decode top
│   ├── dec_decode_ctl.sv    # Instruction decode and issue control
│   ├── dec_ib_ctl.sv        # Instruction buffer
│   ├── dec_gpr_ctl.sv       # General-purpose register file
│   ├── dec_tlu_ctl.sv       # Trap Logic Unit (CSRs, exceptions, commit)
│   └── dec_trigger.sv       # Hardware breakpoint triggers (PC/execute)
├── exu/                     # Execute Unit
│   ├── exu.sv               # EXU top
│   ├── exu_alu_ctl.sv       # ALU (add, logic, shift, compare)
│   ├── exu_mul_ctl.sv       # Multiplier
│   └── exu_div_ctl.sv       # Divider
├── lsu/                     # Load-Store Unit
│   ├── lsu.sv               # LSU top
│   ├── lsu_lsc_ctl.sv       # Load/store control (address, type)
│   ├── lsu_stbuf.sv         # Store buffer and forwarding
│   ├── lsu_dccm_ctl.sv      # DCCM read/write control
│   ├── lsu_dccm_mem.sv      # DCCM memory arrays
│   ├── lsu_ecc.sv           # ECC encode/decode for DCCM
│   ├── lsu_bus_intf.sv      # Bus interface for non-DCCM access
│   ├── lsu_bus_buffer.sv    # Outstanding bus transaction buffer
│   ├── lsu_trigger.sv       # Load/store address/data triggers
│   ├── lsu_addrcheck.sv     # Address range and alignment checks
│   └── lsu_clkdomain.sv     # Clock gating
├── dbg/
│   └── dbg.sv               # Debug module (halt, resume, abstract cmds)
├── dmi/
│   └── rvjtag_tap.sv        # JTAG TAP and DMI transport
└── lib/
    ├── beh_lib.sv           # Behavioral clock, reset, flop cells
    ├── mem_lib.sv           # Memory cell models
    ├── ahb_to_axi4.sv       # Protocol bridges
    ├── axi4_to_ahb.sv
    └── svci_to_axi4.sv
```
