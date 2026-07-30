# VeeR EH1 Benchmark Repository

Agent evaluation benchmarks for the [VeeR EH1](https://github.com/chipsalliance/Cores-VeeR-EH1) RISC-V core. The upstream core is pinned as a git submodule; this repository contains benchmark tasks, grading, and fixture generation only.

## Prerequisites

- Python 3.9+
- Docker (for fixture regeneration)
- Optional for eval: `cursor-agent` or `claude` CLI

## Quick start

```bash
git clone --recurse-submodules <this-repo>
cd <this-repo>

# List suites and tasks
python3 benchmarks/bench.py list

# Validate graders against gold answers
python3 benchmarks/bench.py smoke --suite rtl-debug

# Run one task (requires CURSOR_API_KEY for cursor agent)
python3 benchmarks/bench.py run --suite rtl-debug --agent cursor --tasks dec-ib-i0-wen-polarity
python3 benchmarks/bench.py grade --suite rtl-debug --run-id <run-id>
```

## Upstream core pin

The submodule at [`Cores-VeeR-EH1/`](Cores-VeeR-EH1/) tracks [`veer-core.pin.json`](veer-core.pin.json):

| Field | Value |
| --- | --- |
| Repository | `https://github.com/chipsalliance/Cores-VeeR-EH1.git` |
| Commit | `d04b1c7ae675a63dc4307cacfd10547ec937b928` |

```bash
git submodule update --init Cores-VeeR-EH1
```

Override the core path for development with `VEER_CORE_ROOT`.

## Layout

```
benchmarks/
  bench.py                 # CLI: list, run, grade, smoke, generate
  framework/               # Shared orchestration, grading, runners
  suites/rtl-debug/        # First suite: RTL bug localization
    bugs/                  # Mutation specifications
    tasks/                 # Validated frozen fixtures
    workloads/             # Benchmark-owned testbench overlay
    generation/            # Isolated simulation tooling
infra/veer/                # Pinned Docker environment for regeneration
Cores-VeeR-EH1/            # Upstream submodule (gitlink)
veer-core.pin.json         # Authoritative source pin
```

## Regenerating fixtures

Fixture generation runs Verilator simulations inside Docker and publishes tasks only when baseline passes and the mutation fails.

```bash
docker compose -f infra/veer/docker-compose.yml up -d --build veer-bench
python3 benchmarks/bench.py generate --suite rtl-debug -- --force
python3 benchmarks/bench.py smoke --suite rtl-debug
```

Each validated task records source SHA, generator version, and artifact checksums in `tasks/<id>/task.json`.

## Scoring (rtl-debug)

| Dimension | Weight | Rule |
| --- | ---: | --- |
| File | 0.35 | Exact `design/...` path |
| Line | 0.30 / 0.15 | Exact / within ±5 lines |
| Signal | 0.20 | At least one gold signal named |
| Block | 0.15 | Correct IP block |

**Solved** = correct file and line within ±5.

## Task corpus

Five tasks are validated against the pinned upstream commit (`d04b1c7…`). Seven additional bug specs in `bugs/` are currently **masked** (mutation does not fail verification) and have no committed fixtures until workloads are retuned.

See `benchmarks/suites/rtl-debug/generation-summary.json` after each generate run.

## Updating the upstream pin

1. Update `veer-core.pin.json` and the submodule gitlink.
2. Revalidate mutation snippets in `benchmarks/suites/rtl-debug/bugs/`.
3. Regenerate all fixtures with `--force`.
4. Run `bench.py smoke` and unit tests.

## License

Benchmark tasks and framework code in this repository are provided under the repository license. The upstream VeeR EH1 core is licensed under Apache-2.0; see [`Cores-VeeR-EH1/LICENSE`](Cores-VeeR-EH1/LICENSE).
