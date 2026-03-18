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

- Both hello_world and branch_stress passed on target `default` with snapshot `default`.
- hello_world ran with canned hex fallback; printed "Hello World from SweRV EH1 @WDC !!" and reported minstret=443, mcycle=1362.
- branch_stress compiled from source with riscv64-unknown-elf-gcc; reported minstret=2748, mcycle=3527.
- No errors or failures detected in either run.
