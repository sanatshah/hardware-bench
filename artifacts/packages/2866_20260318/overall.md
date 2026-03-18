# VeeR Verification Loop

- Date: 20260318
- Issue/package ID: 2866
- Overall result: mixed

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | failed | canned hex fallback | hello_world/ |
| cmark_dccm | failed | canned hex fallback | cmark_dccm/ |
| branch_stress | passed | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- `branch_stress` passed using the external RISC-V toolchain build.
- `hello_world` failed during the Verilator build because `g++` hit internal compiler errors (`Bus error signal terminated program cc1plus`) while compiling generated `Vtb_top` sources.
- `cmark_dccm` reached `TEST_PASSED`, but verification still failed because the reported CoreMark CRCs were wrong: list `0x3a84` vs `0xe714`, matrix `0x0` vs `0x1fd7`, and state `0xe10b` vs `0x8e3a`.
