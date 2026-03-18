---
name: Implement
description: Pull an RTL task from the Notion "RTL" database by ID or URL and implement it in the VeeR EH1 codebase. Use when the user provides a Notion task ID, says "work on RTL task", or asks to implement an item from the RTL board.
---

# Notion RTL Task

Fetch a task from the Notion **RTL** database and implement it in the VeeR EH1 RTL codebase.

## Input

The user provides one of:
- A Notion page ID (UUID with or without dashes)
- A Notion page URL (`https://notion.so/...`)

## Workflow

### 1. Fetch and understand the task

Use the Notion MCP `notion-fetch` tool:

```
CallMcpTool: plugin-notion-workspace-notion / notion-fetch
  { "id": "<page_id_or_url>" }
```

Extract from the response:
- **Title** — the task name
- **Status** — current value (Todo / In Progress / Failed / Passed)
- **Description / body** — what needs to be done
- **Any linked pages** — specs, references, related tasks

If the task's Status is already "Passed", confirm with the user before proceeding.

### 2. Mark In Progress

Update the task status so the board reflects active work:

```
CallMcpTool: plugin-notion-workspace-notion / notion-update-page
  { "page_id": "<id>", "command": "update_properties", "properties": { "Status": "In Progress" } }
```

### 3. Locate the relevant RTL files

Use the **rtl-navigation** skill (`references/directory-layout.md`, `references/types-and-signals.md`, `references/tracing-guide.md`) to:
- Identify which IP block owns the work (ifu, dec, exu, lsu, dbg, dmi)
- Find the target module(s) under `Cores-VeeR-EH1/design/`
- Read `veer.sv` for cross-block wiring when the change touches inter-module signals

Key paths:
| Block | Directory |
|-------|-----------|
| Fetch / Branch Prediction | `design/ifu/` |
| Decode / Hazards | `design/dec/` |
| Execute | `design/exu/` |
| Load-Store | `design/lsu/` |
| Debug | `design/dbg/` |
| DMI | `design/dmi/` |
| Top-level wiring | `design/veer.sv` |
| Types / structs | `design/include/veer_types.sv` |

### 4. Implement the change

- Make the RTL edits described by the task.
- Follow existing coding conventions in the target file (indent style, signal naming).
- If the task is a bug fix, add a brief inline comment referencing the Notion task title.
- If the change touches cross-block signals, update both driver and consumer modules.

Post a progress comment to the Notion task at each major step:

```
CallMcpTool: plugin-notion-workspace-notion / notion-create-comment
  { "page_id": "<id>", "rich_text": [{ "text": { "content": "<status message>" } }] }
```

### 5. Verify

Run the verification suite to confirm the change:

```bash
./bin/run_verification.sh hello_world
```

If the task specifies a particular test, run that instead.

### 6. Update final status

Based on verification results, update the Notion task:

- **Passed**: set Status to "Passed", add a summary comment with the verification output path.
- **Failed**: set Status to "Failed", add a comment describing the failure and any partial findings.

```
CallMcpTool: plugin-notion-workspace-notion / notion-update-page
  { "page_id": "<id>", "command": "update_properties", "properties": { "Status": "Passed" } }
```

## Error Handling

| Problem | Action |
|---------|--------|
| Page ID not found | Ask the user to verify the ID and Notion connection |
| Task body is empty or ambiguous | Post a clarifying comment on the task, ask the user |
| RTL module not identified | Search `veer.sv` port list for related signal names |
| Verification fails after edit | Set status to "Failed", report the divergence point |

## Notes

- Property names are case-sensitive; the status values are **Todo**, **In Progress**, **Failed**, **Passed**.
- If the Notion database schema has changed, fetch the database first to confirm property names before updating.
- Prefer small, focused edits over sweeping refactors unless the task explicitly calls for it.
