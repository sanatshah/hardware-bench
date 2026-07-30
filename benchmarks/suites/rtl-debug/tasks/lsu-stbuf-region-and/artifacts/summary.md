# Verification Summary

- Test: `cmark_dccm`
- Target: `default`
- Result: `failed`
- Run log: `<workspace>/benchmarks/suites/rtl-debug/.work/generation/<task>/failing-run/run.log`

## Tail of Run Output

```
g++  -I.  -MMD -I/usr/share/verilator/include -I/usr/share/verilator/include/vltstd -DVM_COVERAGE=0 -DVM_SC=0 -DVM_TRACE=0 -faligned-new -fcf-protection=none -Wno-bool-operation -Wno-sign-compare -Wno-uninitialized -Wno-unused-but-set-variable -Wno-unused-parameter -Wno-unused-variable -Wno-shadow     -std=c++14   -c -o Vtb_top__Syms.o Vtb_top__Syms.cpp\nar -cr Vtb_top__ALL.a Vtb_top.o Vtb_top__1.o Vtb_top__2.o Vtb_top__3.o Vtb_top__4.o Vtb_top__5.o Vtb_top__6.o Vtb_top__7.o Vtb_top__8.o Vtb_top__9.o Vtb_top__10.o Vtb_top___024unit.o Vtb_top__Slow.o Vtb_top__1__Slow.o Vtb_top__2__Slow.o Vtb_top__3__Slow.o Vtb_top__4__Slow.o Vtb_top__5__Slow.o Vtb_top__6__Slow.o Vtb_top__7__Slow.o Vtb_top__8__Slow.o Vtb_top__9__Slow.o Vtb_top___024unit__Slow.o Vtb_top__Syms.o\nranlib Vtb_top__ALL.a\ng++    test_tb_top.o verilated.o Vtb_top__ALL.a      -o Vtb_top\nmake[1]: Leaving directory '<workspace>'\ntouch verilator-build\n./obj_dir/Vtb_top \n\nVerilatorTB: Start of sim\n\nDCCM pre-load from f0040000 to f00415c0\n2K performance run parameters for coremark.\n[0]ERROR! list crc 0x3a84 - should be 0xe714\n[0]ERROR! matrix crc 0x0 - should be 0x1fd7\n[0]ERROR! state crc 0xe10b - should be 0x8e3a\nCoreMark Size    : 666\nTotal ticks      : 689332\nTotal time (secs): 689\nIterat/Sec/MHz   : 1.45\nIterations       : 1\nCompiler version : GCC9.2.0\n\nCompiler flags   : -O2\n\nMemory location  : STATIC\n\nseedcrc          : 0xe9f5\n[0]crclist       : 0x3a84\n[0]crcmatrix     : 0x0\n[0]crcstate      : 0xe10b\n[0]crcfinal      : 0x3a84\nErrors detected\n\nFinished : minstret = 820844, mcycle = 705497\nSee "exec.log" for execution trace with register updates..\n\nTEST_PASSED\n- <workspace> Verilog $finish\n\nVerilatorTB: End of sim
```
