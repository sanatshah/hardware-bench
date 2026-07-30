---
name: run-benchmark-eval
description: Runs benchmark evaluations via benchmarks/bench.py — list suites, smoke-test graders, run cursor-agent or Claude Code against tasks, grade results, and summarize reports. Use when the user asks to run, grade, or evaluate any benchmark suite (e.g. rtl-debug) or compare agent performance.
---

# Run Benchmark Eval

Use this skill when the user wants to **run**, **grade**, or **smoke-test** any benchmark suite under `benchmarks/suites/`.

Do not modify the upstream submodule during eval. Sandboxes are isolated under `$TMPDIR/veer-bench/` or `benchmarks/.work/`.

## Pre-flight

Before `bench.py run`:

1. **Submodule initialized** — `git submodule update --init Cores-VeeR-EH1`
2. **Suite exists** — `python3 benchmarks/bench.py list`
3. **Tasks exist** — at least one `benchmarks/suites/<suite>/tasks/*/expected.json`
4. **Agent available** — for `cursor`: `cursor-agent` on PATH + `CURSOR_API_KEY`; for `claude`: `claude` CLI

If rtl-debug tasks are missing or stale:

```bash
docker compose -f infra/veer/docker-compose.yml up -d --build veer-bench
python3 benchmarks/bench.py generate --suite rtl-debug -- --force
```

## Workflow

```
Task Progress:
- [ ] Pre-flight: submodule, list suites, tasks, agent credentials
- [ ] (Optional) Regenerate fixtures against pinned core
- [ ] Run eval
- [ ] Grade results
- [ ] Report summary
```

### Run eval

```bash
python3 benchmarks/bench.py run --suite rtl-debug --agent cursor
python3 benchmarks/bench.py run --suite rtl-debug --agent cursor --tasks dec-ib-i0-wen-polarity
python3 benchmarks/bench.py grade --suite rtl-debug --run-id <run-id>
python3 benchmarks/bench.py smoke --suite rtl-debug
```

## Related docs

- Framework README: `benchmarks/README.md`
- RTL debug suite: `benchmarks/suites/rtl-debug/README.md`
- Repo README: `README.md`
