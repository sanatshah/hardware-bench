---
name: artifact-inspection
description: Read and interpret VeeR EH1 verification run artifacts from an artifacts/runs/ directory. Use when an investigator agent needs to understand the full context of a failing run before diving into RTL.
---

# Artifact Inspection

Use this skill to read and interpret the verification artifacts from a VeeR EH1 run directory.

## Reference Files

| Need | File |
|------|------|
| Directory structure and metadata schema | [references/artifact-structure.md](references/artifact-structure.md) |
| Order to read artifacts (1–8) | [references/reading-order.md](references/reading-order.md) |
| Failure classification table | [references/failure-classification.md](references/failure-classification.md) |

## Finding the Latest Run

```bash
# Most recent artifact directory
ls -td artifacts/runs/*/ | head -1

# Latest failing run
for d in $(ls -td artifacts/runs/*/); do
  if grep -q '"failed"' "$d/metadata.json" 2>/dev/null; then
    echo "$d"; break
  fi
done
```

## What to Report

After inspecting artifacts, report:

1. The **artifact directory path** you inspected
2. The **failure classification** from the table in [references/failure-classification.md](references/failure-classification.md)
3. The **key evidence** (specific lines from exec.log or run.log)
4. Which **investigator(s)** should own the deep investigation
