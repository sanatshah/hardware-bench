---
name: amd-veer-demo-reset
description: Restores the AMD VeeR EH1 demo to a known-good state by reverting injected bugs and rerunning a smoke test. Use when the user asks to reset the demo, clean up after a live run, or make sure the repo is back to baseline before another presentation.
---

# AMD VeeR Demo Reset

Use this skill to leave the demo in a clean, demo-ready state.

## Reset Commands

```bash
./bin/inject_bug.sh --revert
./bin/inject_bug.sh --status
./bin/run_verification.sh hello_world
```

## Success Criteria

- All scenarios report inactive
- `hello_world` passes
- The latest artifact directory contains a passing `summary.md`

## When to Use

- After running `scenario B`
- Before a live customer demo
- After experimenting with alternative bug scenarios

## Response Pattern

When you use this skill:

1. Confirm the injected bug state was cleared.
2. Confirm the baseline smoke test passed.
3. Mention the latest artifact directory for the clean run.
