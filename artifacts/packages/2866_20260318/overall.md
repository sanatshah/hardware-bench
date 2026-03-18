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
- `cmark_dccm` failed because CoreMark CRC values were incorrect (`list=0x3a84` vs `0xe714`, `matrix=0x0` vs `0x1fd7`, `state=0xe10b` vs `0x8e3a`).
