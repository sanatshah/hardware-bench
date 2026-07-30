# RTL Debugging Benchmark

Frozen-fixture eval set for localizing injected VeeR EH1 RTL bugs. Each task gives an agent a failing verification artifact bundle plus a read-only RTL tree with exactly one mutated line.

## Layout

```
benchmarks/suites/rtl-debug/
  bugs/                 # Mutation specifications (JSON)
  tasks/                # Validated frozen fixtures (committed)
  workloads/            # Benchmark-owned testbench overlay
  generation/           # Isolated simulation tooling (Docker)
  lib/                  # inject.py, fixture.py
  tools/generate.py     # Disposable checkout -> simulate -> freeze
  suite.py              # Suite implementation
  prompt_template.md    # Task prompt template
```

## Upstream pin

Fixtures are generated against the pinned submodule at `Cores-VeeR-EH1/` (see repo-root `veer-core.pin.json`). Mutation snippets in `bugs/` must match the pinned upstream sources.

## Generate fixtures

Requires Docker (`infra/veer/docker-compose.yml`):

```bash
docker compose -f infra/veer/docker-compose.yml up -d --build veer-bench
python3 benchmarks/bench.py generate --suite rtl-debug -- --force
```

Per bug, the generator:

1. Materializes a disposable checkout (pinned core + workload overlay)
2. Runs baseline verification (must pass)
3. Applies the mutation and re-runs verification (must fail)
4. Publishes artifacts, mutated RTL overlay, gold labels, and checksums into `tasks/<bug-id>/`

Masked mutations (still pass after injection) are recorded in `generation-summary.json` and are not published.

## Run eval

```bash
python3 benchmarks/bench.py run --suite rtl-debug --agent cursor --tasks dec-ib-i0-wen-polarity
python3 benchmarks/bench.py grade --suite rtl-debug --run-id <run-id>
python3 benchmarks/bench.py smoke --suite rtl-debug
```

Sandboxes land under `$TMPDIR/veer-bench/rtl-debug/` (override with `BENCH_WORK_DIR`).

## Scoring

| Dimension | Weight | Rule |
| --- | ---: | --- |
| File | 0.35 | Exact `design/...` path |
| Line | 0.30 / 0.15 | Exact / within ±5 lines |
| Signal | 0.20 | At least one gold signal named |
| Block | 0.15 | Correct IP block |

**Solved** = correct file and line within ±5.

## Answer schema

```json
{
  "block": "lsu",
  "file": "design/lsu/lsu_stbuf.sv",
  "line": 295,
  "signals": ["jit_in_same_region"],
  "confidence": "high",
  "reasoning": "One paragraph."
}
```
