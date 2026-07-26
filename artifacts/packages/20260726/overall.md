# VeeR Verification Loop

- Date: 20260726
- Overall result: mixed

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | passed | canned hex fallback | hello_world/ |
| cmark_dccm | failed | canned hex fallback | cmark_dccm/ |
| branch_stress | passed | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- hello_world and branch_stress passed after sequential retry (initial parallel attempt hit Docker startup / shared obj_dir race).
- cmark_dccm failed with CoreMark CRC mismatches (list/matrix/state) and "Errors detected" despite TEST_PASSED from the TB finish path.
- No Notion task was provided; status update skipped.
