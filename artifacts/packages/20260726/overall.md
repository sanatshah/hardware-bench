# VeeR Verification Loop

- Date: 20260726
- Overall result: failed

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | failed | canned hex fallback | hello_world/ |
| cmark_dccm | failed | canned hex fallback | cmark_dccm/ |
| branch_stress | failed | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- All three programs failed during the Verilator build/link stage; no simulation ran (`console.log` / exec traces empty).
- `hello_world` hit invalid/missing PCH (`Vtb_top__pch.h.fast`) while compiling `obj_dir`.
- `cmark_dccm` and `branch_stress` both failed linking `Vtb_top` with undefined references (`___eval_act`, `___eval_nba`, `___act_sequent__TOP__*`), consistent with a corrupted or raced parallel Verilator build of shared `obj_dir`.
- Likely root cause: concurrent `run_verification.sh` invocations sharing `/workspace/Cores-VeeR-EH1/obj_dir`.
