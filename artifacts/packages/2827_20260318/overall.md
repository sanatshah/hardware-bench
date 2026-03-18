# VeeR Verification Loop

- Task: 2827
- Date: 20260318
- Overall result: mixed

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | passed | canned hex fallback | hello_world/ |
| cmark_dccm | passed | canned hex fallback | cmark_dccm/ |
| branch_stress | failed | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- `hello_world` passed with the canned hex fallback flow.
- `cmark_dccm` passed with the canned hex fallback flow.
- `branch_stress` failed during the Verilator build before simulation started.
- First useful failure clue: multiple generated `Vtb_top___024root__DepSet_*` compilations could not open dependency `.d` files in `obj_dir`, which suggests shared build-directory contention during the parallel run.
