---
name: run-verification
description: Runs the fixed VeeR EH1 verification loop for `hello_world` and `branch_stress`, creates a dated package folder with subfolders per test containing output files, commits and pushes the artifacts, publishes results as pages in Notion under RTL (with each artifact as a subpage), and updates the user-provided Notion task's documentation link and status (Passed/Failed) based on the run. Requires the user to pass in the Notion task (URL, page ID, or task title). Use only when explicitly invoked for this workflow.
---

# VeeR Notion Loop

Use this skill only when the user explicitly wants the two-program verification loop plus Notion publication. The user must pass in the Notion task (URL, page ID, or task title) when invoking.

## Required Inputs

- **Notion task** (required): The user must pass in the Notion task to update. Accept any of:
  - **Notion page URL** (e.g. `https://www.notion.so/workspace/Page-Title-abc123def456...`)
  - **Notion page ID** (UUID, e.g. `abc123def456789...`)
  - **Task title** (e.g. `AD-1`, `HWV-123`) — search for it via `notion-search`
- Access to the Notion workspace with an "RTL" page
- Notion MCP access for search, page creation, and content updates

### Resolving the Notion Task

1. If the user provides a URL: extract the page ID from the path (the 32-char hex string before any `?`).
2. If the user provides a page ID: use it directly.
3. If the user provides a task title: call `notion-search` with that query and pick the matching task page.
4. Fetch the task page to get its title; use that title as the run ID for package naming (e.g. `AD-1_20260317`).
5. If the user does not provide a Notion task, ask for it before doing any work.

## Workspace Assumptions

- Repo root: `.`
- Verification wrapper: `bin/run_verification.sh`
- Run artifacts: `artifacts/runs/`
- Package output: `artifacts/packages/`

## Cleanup Before Run

Before running verification, remove old run artifacts so the new runs produce fresh output in a clean directory:

```bash
rm -rf artifacts/runs/*
```

Run this once at the start of the loop, before the first `run_verification.sh` invocation.

## Verification Loop

Run these two commands in order:

```bash
./bin/run_verification.sh hello_world
./bin/run_verification.sh branch_stress --toolchain
```

After each run:

1. Capture the fresh artifact directory under `artifacts/runs/`.
2. Read that run's `summary.md` and `metadata.json`.
3. Copy the run's output files into `artifacts/packages/<ID>_<YYYYMMDD>/<test_name>/`.
4. Record result, toolchain mode, and any failure notes.

Do not stop after the first failure unless the user explicitly asks. The Notion pages should show both results even if one fails.

## Packaging

Create a dated package directory with subfolders per test:

```bash
pkg_dir="artifacts/packages/<ID>_<YYYYMMDD>"
mkdir -p "$pkg_dir/hello_world" "$pkg_dir/branch_stress"
```

Copy each run's output files into the corresponding subfolder:

```bash
# After hello_world run
cp -r "$run_dir"/* "$pkg_dir/hello_world/"

# After branch_stress run
cp -r "$run_dir"/* "$pkg_dir/branch_stress/"
```

After both runs complete, write an overall pass/fail markdown file at the package root:

```bash
cat > "$pkg_dir/overall.md" << 'EOF'
# VeeR Verification Loop

- Date: <YYYYMMDD>
- ID: <ID>
- Overall result: <passed|failed|mixed>

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | ... | canned hex fallback | hello_world/ |
| branch_stress | ... | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- Summarize the main pass/fail outcome in 2-4 bullets.
- If a run failed, include the first useful failure clue from summary.md.
EOF
```

Replace placeholders with actual values. Overall result is `passed` if both tests passed, `failed` if any failed, `mixed` if one passed and one failed.

Resulting structure:

```
artifacts/packages/<ID>_<YYYYMMDD>/
  overall.md
  hello_world/
    run.log, metadata.json, summary.md, exec.log, console.log, trace_port.csv, ...
  branch_stress/
    run.log, metadata.json, summary.md, exec.log, console.log, trace_port.csv, ...
```

Keep the original artifact directories in `artifacts/runs/` in place.

## Commit and Push Artifacts

After packaging is complete, commit and push the artifacts. The `artifacts/` directory may be in `.gitignore`; use `git add -f` to include it:

```bash
git add -f artifacts/packages/<ID>_<YYYYMMDD>/
git add -f artifacts/runs/
git status   # verify staged files
git commit -m "VeeR verification artifacts: <ID>_<YYYYMMDD>"
git push
```

If the directory is not a git repository, or if `git add`/`git commit`/`git push` fails (e.g. no remote configured, permission denied), report the error and continue with the Notion workflow. Do not block the rest of the loop on commit/push success.

## Notion Workflow

Before calling any Notion MCP tool, read its schema file first.

Use the Notion MCP flow in this order:

1. Read the schema files for `notion-search`, `notion-create-pages`, and `notion-update-page`.
2. Search for "RTL" to locate the parent page.
3. Create a page with title `<ID>_<YYYYMMDD>` under RTL.
4. For each process (hello_world, branch_stress), create a process subpage under `<ID>_<YYYYMMDD>`, then create one subpage per artifact file under each process subpage.

### Page Hierarchy

```
RTL (existing page)
└── <ID>_<YYYYMMDD> (e.g., HWV-123_20260317)
    ├── hello_world (process subpage; contains summary overview)
    │   ├── summary.md
    │   ├── metadata.json
    │   ├── exec.log
    │   ├── console.log
    │   ├── run.log
    │   ├── trace_port.csv
    │   ├── cloud-agent-brief.md
    │   └── jira-automation-payload.json
    └── branch_stress
        ├── summary.md
        ├── metadata.json
        ├── exec.log
        ├── console.log
        ├── run.log
        ├── trace_port.csv
        ├── cloud-agent-brief.md
        └── jira-automation-payload.json
```

### Artifact Subpages

For each process, create a process subpage first (title: `hello_world` or `branch_stress`) with a brief overview (summary.md content or high-level result). Then create one subpage per artifact file under that process subpage:

| Artifact file | Subpage title | Content |
| --- | --- | --- |
| summary.md | summary.md | Full contents as Notion Markdown |
| metadata.json | metadata.json | JSON in a code block |
| exec.log | exec.log | Log content; wrap in code block if large |
| console.log | console.log | Log content |
| run.log | run.log | Log content |
| trace_port.csv | trace_port.csv | CSV content; truncate if very large (>~50KB) |
| cloud-agent-brief.md | cloud-agent-brief.md | Full contents |
| jira-automation-payload.json | jira-automation-payload.json | JSON in a code block |

Include only artifacts that exist in the package subfolder. Use Notion-flavored Markdown. Fetch the MCP resource at `notion://docs/enhanced-markdown-spec` for the complete specification. For very large files, include a truncated excerpt and note the full file path in the package.

### Creating Pages

1. Call `notion-search` with query "RTL" to find the parent page ID.
2. Create the `<ID>_<YYYYMMDD>` page with `notion-create-pages`:
   - `parent`: `{"page_id": "<rtl_tracker_page_id>"}`
   - `pages`: one page with `properties: {"title": "<ID>_<YYYYMMDD>"}` and content summarizing the overall run (date, ID, overall result, high-level table).
3. Fetch the newly created page to get its ID and URL (e.g., `https://www.notion.so/...`).
4. Create process subpages and artifact subpages:
   - Create each process subpage (hello_world, branch_stress) under `<ID>_<YYYYMMDD>` with `parent`: `{"page_id": "<id_date_page_id>"}`.
   - For each process, create artifact subpages under the process subpage: one page per artifact file (summary.md, metadata.json, exec.log, console.log, run.log, trace_port.csv, cloud-agent-brief.md, jira-automation-payload.json). Use the filename (without path) as the subpage title. Set `content` to the file contents—use code blocks for .log, .json, .csv; use Notion Markdown for .md. Truncate files larger than ~50KB and note the package path.
5. **Update the Notion task**: Use the task page ID the user provided (or resolved from URL/title). Call `notion-update-page` with `command: "update_properties"` to set the task's `Documentation Link` to the path to the artifacts in the repo (e.g. `artifacts/packages/<ID>_<YYYYMMDD>/`) and `Status` to `"Passed"` or `"Failed"` based on the overall run result. If property names differ, fetch the task database first to get the exact schema.

### Updating the Notion Task

After creating the top-level `<ID>_<YYYYMMDD>` page:

1. Read the schema for `notion-update-page`.
2. Use the task page ID that was resolved from the user's input (URL, page ID, or search by title).
3. Determine the overall result: `"Passed"` if both hello_world and branch_stress passed; `"Failed"` if any failed (including mixed).
4. Call `notion-update-page`:
   - `page_id`: the task page ID (from user input)
   - `command`: `"update_properties"`
   - `properties`: `{"Documentation Link": "artifacts/packages/<ID>_<YYYYMMDD>/", "Status": "<Passed|Failed>"}` (use exact property names from the task database schema; common alternatives: `documentation link`, `status`, `State`, etc.)

## Page Body Format (ID_DATE page)

Use this body shape for the top-level `<ID>_<YYYYMMDD>` page:

```markdown
# VeeR Verification Loop

- Date: `<YYYYMMDD>`
- ID: `<ID>`
- Overall result: `<passed|failed|mixed>`

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Subfolder |
| --- | --- | --- | --- |
| hello_world | ... | canned hex fallback | hello_world/ |
| branch_stress | ... | riscv64-unknown-elf-gcc | branch_stress/ |

## Notes

- Summarize the main pass/fail outcome in 2-4 bullets.
- If a run failed, include the first useful failure clue from `summary.md`.
```

## Response Pattern

When using this skill:

1. State that you are running the `hello_world` plus `branch_stress` Notion publication loop.
2. Report both run results and the package directory `artifacts/packages/<ID>_<YYYYMMDD>/` with its `overall.md` and `hello_world/`, `branch_stress/` subfolders.
3. Report whether the commit and push of artifacts succeeded or failed (and why, if it failed).
4. Report the Notion page hierarchy: RTL → `<ID>_<YYYYMMDD>` → process subpages (hello_world, branch_stress) → artifact subpages (exec.log, trace_port.csv, etc.).
5. Report the Notion page URLs or identifiers for the created pages.
6. Report whether the Notion task was updated (documentation link and status set to Passed/Failed).
7. If RTL could not be found, say so clearly and ask the user to create it or provide its URL.
