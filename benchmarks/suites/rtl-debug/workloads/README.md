# Benchmark workload overlay

These testbench sources extend the pinned upstream VeeR EH1 submodule for
benchmark fixture generation. They are copied into disposable checkouts under
`testbench/asm/` and `testbench/hex/` before simulation.

Upstream at the pinned commit provides baseline workloads such as `cmark_dccm`
and `hello_world_iccm`. This overlay adds the custom workloads referenced by
`bugs/*.json` (`basic_smoke`, `branch_stress`, etc.) plus shared helpers like
`demo_test.h`.
