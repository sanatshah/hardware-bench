# VeeR Verification Loop

- Date: 20260318
- Issue/package ID: 2866
- Overall result: mixed

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | passed | canned hex fallback | hello_world/ |
| cmark_dccm | failed | canned hex fallback | cmark_dccm/ |
| branch_stress | passed | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- `hello_world` passed cleanly using canned hex fallback.
- `branch_stress` passed using the external RISC-V toolchain build.
- `cmark_dccm` failed during the Verilator build when generated dependency files such as `Vtb_top___024root__DepSet_h9ad02603__0.d` could not be opened or created, and `make` exited with `Error 2`.
