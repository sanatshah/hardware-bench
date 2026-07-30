# Benchmark Evaluation Framework

Unified CLI for running agent evaluations against pluggable benchmark suites.

## Layout

```
benchmarks/
  bench.py                 # CLI entrypoint
  framework/               # Shared eval machinery
  suites/                  # One directory per benchmark
    rtl-debug/             # RTL bug localization suite
  runs/<suite>/<run-id>/   # Results (gitignored)
  $TMPDIR/veer-bench/      # Sandboxes outside repo (override with BENCH_WORK_DIR)
```

## Quick start

```bash
git submodule update --init Cores-VeeR-EH1

python3 benchmarks/bench.py list
python3 benchmarks/bench.py smoke --suite rtl-debug
python3 benchmarks/bench.py run --suite rtl-debug --agent cursor --tasks dec-ib-i0-wen-polarity
python3 benchmarks/bench.py grade --suite rtl-debug --run-id <run-id>
```

## Regenerating fixtures

```bash
docker compose -f infra/veer/docker-compose.yml up -d --build veer-bench
python3 benchmarks/bench.py generate --suite rtl-debug -- --force
```

## CLI reference

| Command | Purpose |
| --- | --- |
| `list` | Show registered suites and agents |
| `run` | Execute tasks against one or more agents |
| `grade` | Score a completed run |
| `scores` | View `scores.json` for a graded run |
| `smoke` | Validate grader against perfect gold answers |
| `generate` | Run suite fixture generator (pass-through args after `--`) |

See [suites/rtl-debug/README.md](suites/rtl-debug/README.md) for suite-specific details.
