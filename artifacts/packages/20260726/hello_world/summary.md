# Verification Summary

- Test: `hello_world`
- Target: `default`
- Snapshot: `default`
- Config params: `<none>`
- Result: `failed`
- Toolchain mode: `canned hex fallback`
- Waveform: `sim.vcd` (if sim completed)
- Run log: `/Users/sunny/Projects/amd/artifacts/runs/20260726-120201-hello_world/run.log`

## Tail of Run Output

```
g++ -Os  -I.  -MMD -I/usr/share/verilator/include -I/usr/share/verilator/include/vltstd -DVM_COVERAGE=0 -DVM_SC=0 -DVM_TIMING=0 -DVM_TRACE=1 -DVM_TRACE_FST=0 -DVM_TRACE_VCD=1 -faligned-new -fcf-protection=none -Wno-bool-operation -Wno-shadow -Wno-sign-compare -Wno-tautological-compare -Wno-uninitialized -Wno-unused-but-set-parameter -Wno-unused-but-set-variable -Wno-unused-parameter -Wno-unused-variable    -std=c++17   -include Vtb_top__pch.h.fast -c -o Vtb_top___024root__DepSet_h9ad02603__5.o Vtb_top___024root__DepSet_h9ad02603__5.cpp\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top.o] Error 1\nmake[1]: *** Waiting for unfinished jobs....\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h7f86b803__0.o] Error 1\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h9ad02603__0.o] Error 1\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h9ad02603__1.o] Error 1\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h9ad02603__2.o] Error 1\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h9ad02603__4.o] Error 1\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h9ad02603__3.o] Error 1\ncc1plus: error: one or more PCH files were found, but they were invalid\ncc1plus: note: use -Winvalid-pch for more information\n<command-line>: fatal error: Vtb_top__pch.h.fast: No such file or directory\ncompilation terminated.\nmake[1]: *** [/usr/share/verilator/include/verilated.mk:275: Vtb_top___024root__DepSet_h9ad02603__5.o] Error 1\nmake[1]: Leaving directory '/workspace/Cores-VeeR-EH1/obj_dir'\nmake: *** [/workspace/Cores-VeeR-EH1/tools/Makefile:100: verilator-build] Error 2
```

## Tail of Exec Trace

```

```
