# VeeR EH1 Verification Demo

AMD VeeR EH1 RISC-V core verification environment with Docker-based builds and a automated investigation orchestration using a Notion database as the manager


<img width="3666" height="1768" alt="image" src="https://github.com/user-attachments/assets/eaae109d-1c18-4799-ab5c-797ac53247e2" />


## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) (and Docker Compose)
- The repo is mounted at `/workspace` inside the container; all Verilator builds and simulations run in the `veer-dev` service.

## Quick Start

Start the container and run a single verification test:

```bash
./bin/run_verification.sh hello_world
```

Run the full verification suite:

```bash
./bin/run_all_verification.sh
```

## Cursor Skills

### Running verification

| Skill | When to use it |
|-------|----------------|
| [`veer-single-verification`](.cursor/skills/veer-single-verification/SKILL.md) | One test via `bin/run_verification.sh` (named workloads, reruns, options). |
| [`veer-batch-verification`](.cursor/skills/veer-batch-verification/SKILL.md) | Full suites via `bin/run_all_verification.sh` (`smoke`, `existing`, `new`, `all`). |
| [`run-batch-verification`](.cursor/skills/run-batch-verification/SKILL.md) | Same suite idea, but orchestrated per test (parallel single-test runners and batch summaries). |
| [`run-verification`](.cursor/skills/run-verification/SKILL.md) | **Explicit only:** fixed three-test loop (`hello_world`, `cmark_dccm`, `branch_stress`), packaged artifacts, commit/push. |

### Demo lifecycle

| Skill | When to use it |
|-------|----------------|
| [`veer-demo-runner`](.cursor/skills/veer-demo-runner/SKILL.md) | Local demo: baseline run, bug injection, failure reproduction, artifact generation. |
| [`veer-demo-reset`](.cursor/skills/veer-demo-reset/SKILL.md) | Revert injected demo bugs and confirm smoke (`hello_world`) is green again. |

### Triage and investigation

| Skill | When to use it |
|-------|----------------|
| [`veer-demo-triage`](.cursor/skills/veer-demo-triage/SKILL.md) | Hand off or analyze a demo failure from `artifacts/runs/` (Jira payload, cloud brief, investigator prompts). |
| [`investigator-triage`](.cursor/skills/investigator-triage/SKILL.md) | Same triage pattern for packaged runs under `artifacts/packages/<task>/`. |
| [`artifact-inspection`](.cursor/skills/artifact-inspection/SKILL.md) | Read and interpret a run directory before diving into RTL. |
| [`exec-log-analysis`](.cursor/skills/exec-log-analysis/SKILL.md) | Locate the first divergence in `exec.log` (PC, retire, writeback). |
| [`cross-block-diagnosis`](.cursor/skills/cross-block-diagnosis/SKILL.md) | Trace failures that span IFU, decode, LSU, execute, or pipeline interactions. |
| [`rtl-navigation`](.cursor/skills/rtl-navigation/SKILL.md) | Find modules and signals under `Cores-VeeR-EH1/design/`. |
| [`jira-investigator-workflow`](.cursor/skills/jira-investigator-workflow/SKILL.md) | Pull context from a Jira issue and post structured findings (Atlassian MCP). |

### RTL tasks (Notion)

| Skill | When to use it |
|-------|----------------|
| [`implement`](.cursor/skills/implement/SKILL.md) | Fetch an item from the Notion **RTL** database and implement it in the VeeR EH1 tree. |

## Automations

The `automations/` directory contains markdown files that define cloud-agent automation workflows wired into **Notion**. These automations orchestrate parallel investigator workers that each target a specific IP block to determine whether it is the source of a verification failure.

### How it works

1. **`rtl_verification_failure.md`** — Parent orchestrator. When a verification failure is detected, it spawns one child task per investigator prompt in `bin/investigator-prompts/`, tracking them all through the Notion RTL database.
2. **`rtl_verification_failure_investigator.md`** — Child investigator. Each worker picks up its scoped prompt, inspects the failure artifacts, and posts findings back as comments on the parent Notion task. When all investigators finish, the parent task advances to "Attempting Fix".
3. **`rtll_verification_fix.md`** — Fix agent. Reads the parent task intent and the aggregated investigator comments, attempts a fix, opens a PR, and updates the Notion task to "Fix Review".

Investigator prompts live in `bin/investigator-prompts/` and cover every major IP block:

| Prompt | IP Block |
|--------|----------|
| `decode-investigator.md` | Decode and hazards |
| `ifu-investigator.md` | Instruction fetch unit |
| `lsu-investigator.md` | Load-store unit |
| `exu-investigator.md` | Execute (ALU/MUL/DIV) |
| `pipeline-investigator.md` | Cross-pipeline interactions |
| `trigger-investigator.md` | Trigger module |
| `dma-investigator.md` | DMA |
| `ecc-investigator.md` | ECC |
| `compress-investigator.md` | Compressed instruction handling |
| `dbg-investigator.md` | Debug |
| `dmi-investigator.md` | DMI |
| `tlu-investigator.md` | Trap / TLU |

### Notion Database Setup

The automations rely on an **RTL** database in Notion with the following columns and options.

**Database list view** — columns: `ID`, `Intent`, `Status`, `Agent State`, `Parent ID`.

![RTL database list view](docs/notion-rtl-database.png)

**Status options** — To-do: `Todo`; In progress: `In Progress`, `Failed`, `Passed`, `Attempting Fix`, `Failed Investigator`; Complete: `Fix Review`, `Failed Verification Swarm`, `Done`.

![Status property options](docs/notion-status-options.png)

**Agent State options** — `Swarm`, `Idle`, `Active`.

![Agent State property options](docs/notion-agent-state-options.png)

## Verification Scripts

| Script | Purpose |
|--------|---------|
| `bin/run_verification.sh [test-name]` | Run one test (default: `hello_world`). Writes artifacts to `artifacts/runs/<timestamp>-<test>/`. |
| `bin/run_all_verification.sh` | Run a batch of tests. Use `--suite smoke`, `existing`, `new`, or `all` (default). |

### Single test options

```bash
./bin/run_verification.sh cmark_dccm --target default --debug --toolchain
```

- `--target <target>` — VeeR target (`default`, `default_ahb`, `default_pd`, `high_perf`)
- `--snapshot <name>` — Snapshot name (default: target name)
- `--conf-params <params>` — Extra `veer.config` params (e.g. `-set=iccm_enable`)
- `--toolchain` — Build from source with `riscv64-unknown-elf-gcc` instead of canned hex
- `--debug` — Enable waveform generation (`sim.vcd`)
- `--emit-webhook` — POST failure payload to Jira automation webhook

### Batch options

```bash
./bin/run_all_verification.sh --suite smoke --stop-on-fail
```

- `--suite <name>` — `all`, `existing`, `new`, or `smoke`
- `--toolchain` — Build source tests with toolchain
- `--emit-webhook` — Forward per-test failures to Jira webhook
- `--stop-on-fail` — Stop at first failing test (default: keep going)

## Directory Structure

```
├── Cores-VeeR-EH1/          # VeeR EH1 RTL, testbench, tools (source of truth)
│   ├── design/              # RTL (ifu, dec, exu, lsu, dbg, dmi)
│   ├── configs/             # veer.config, snapshots
│   ├── testbench/           # Tests (asm, hex)
│   └── tools/               # Makefile, build scripts
├── automations/             # Notion cloud-agent automation workflows
├── bin/                     # Verification and demo scripts
│   ├── run_verification.sh   # Single-test runner
│   ├── run_all_verification.sh
│   ├── lib.sh               # Shared helpers (ensure_container, compose_exec, etc.)
│   └── investigator-prompts/ # Scoped prompts for decode, LSU, IFU, pipeline, etc.
├── docs/                    # Documentation assets (Notion setup screenshots)
├── .cursor/skills/          # Cursor Agent Skills (verification, triage, RTL, demo)
├── artifacts/               # Run outputs (runs/, batches/)
├── docker-compose.yml       # veer-dev service
└── Dockerfile               # Verilator, RISC-V GCC, Perl, Python
```

## Artifacts

Each run produces:

- `run.log` — Build and simulation log
- `exec.log` — Instruction trace with GPR updates
- `console.log` — Console output (pass/fail for canned tests)
- `trace_port.csv` — Trace port log
- `summary.md` — Human-readable summary
- `metadata.json` — Machine-readable run metadata
- `jira-automation-payload.json` — Payload for Jira automation
- `cloud-agent-brief.md` — Handoff for scoped investigators

## Core Design

The VeeR EH1 is organized by IP blocks:

- `design/ifu/` — Fetch and branch prediction
- `design/dec/` — Decode and hazards
- `design/exu/` — Execute (ALU/MUL/DIV)
- `design/lsu/` — Load-store
- `design/dbg/` — Debug
- `design/dmi/` — DMI

See [Cores-VeeR-EH1/README.md](Cores-VeeR-EH1/README.md) for build details, configuration (`veer.config`), and test descriptions.
