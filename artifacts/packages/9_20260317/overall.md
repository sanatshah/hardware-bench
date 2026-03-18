# VeeR Verification Loop

- Date: 20260317
- ID: 9
- Overall result: passed

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | passed | canned hex fallback | hello_world/ |
| branch_stress | passed | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- Both hello_world and branch_stress passed.
- hello_world: minstret = 443, mcycle = 1362
- branch_stress: minstret = 2748, mcycle = 3527
