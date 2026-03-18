---
name: run-verification
description: Runs the fixed AMD VeeR EH1 verification loop for `hello_world` and `branch_stress`, zips each run artifact directory, and publishes a dated Confluence results page for a Jira ticket in AMD-Demo. Use only when explicitly invoked for this workflow.
---

# AMD VeeR Confluence Loop

Use this skill only when the user explicitly wants the two-program verification loop plus Confluence publication.

## Required Inputs

- Get the JIRA ticket ID from the current branch name
- Access to the AMD-Demo Confluence destination
- Atlassian MCP access for page discovery, page creation, and Jira transitions

If the Jira ticket key is missing, ask for it before doing any work.

## Workspace Assumptions

- Repo root: `.`
- Verification wrapper: `bin/run_verification.sh`
- Run artifacts: `artifacts/runs/`
- Package output: `artifacts/packages/`
- Environment: Load required variables from `.env` at repo root before any step that needs them (e.g. attachment upload).

## Verification Loop

Run these two commands in order:

```bash
./bin/run_verification.sh hello_world
./bin/run_verification.sh branch_stress --toolchain
```

After each run:

1. Capture the fresh artifact directory under `artifacts/runs/`.
2. Read that run's `summary.md` and `metadata.json`.
3. Record result, toolchain mode, and any failure notes.

Do not stop after the first failure unless the user explicitly asks. The page should show both results even if one fails.

## Packaging

Create a dated package directory:

```bash
mkdir -p "artifacts/packages/<YYYYMMDD>-<JIRA-TICKET>"
```

Zip each full run directory while preserving its folder structure:

```bash
run_base="$(basename "$run_dir")"
(cd artifacts/runs && zip -r "../packages/<YYYYMMDD>-<JIRA-TICKET>/${run_base}.zip" "$run_base")
```

Create one zip per program. Keep the original artifact directories in place.

## Atlassian API Reference

For Confluence REST API calls (including attachment upload), Atlassian supports two auth patterns:

1. **Basic auth (API token)** — Use the site URL directly:
   - `https://<your-domain>.atlassian.net/wiki/rest/api/...`
   - Auth: `-u "$CONFLUENCE_EMAIL:$CONFLUENCE_API_TOKEN"`

2. **OAuth 2.0 (3LO)** — Use the API gateway with `cloudId`:
   - Base: `https://api.atlassian.com/ex/confluence/{cloudId}/{api}`
   - Example: `https://api.atlassian.com/ex/confluence/564eb250-21c1-45d7-81f9-527d6bf705ad/rest/api/content/12345/child/attachment`
   - Auth: `-H "Authorization: Bearer $ACCESS_TOKEN"`
   - Get `cloudId` via `getAccessibleAtlassianResources` or `https://api.atlassian.com/oauth/token/accessible-resources`

If Basic auth returns 403 on attachment upload, the API token may lack attachment scope. Consider OAuth 2.0 (3LO) with `write:confluence-content` scope. See [OAuth 2.0 (3LO) apps - Construct the request URL](https://developer.atlassian.com/cloud/confluence/oauth-2-3lo-apps/#3-2-construct-the-request-url).

## Confluence Workflow

Before calling any Atlassian MCP tool, read its schema file first.

Use the Atlassian MCP flow in this order:

1. Read the schema files for `getAccessibleAtlassianResources`, `getConfluenceSpaces`, `searchConfluenceUsingCql`, and `createConfluencePage`.
2. Resolve the correct `cloudId`.
3. Resolve the AMD-Demo destination. Prefer the AMD-Demo space if it exists. If AMD-Demo is a parent page instead, find its page ID and use that as `parentId`.
4. Create a page with title `<YYYYMMDD>_<JIRA-TICKET>`.
5. Use `contentFormat: markdown`.

## Jira Status Workflow

Before calling any Jira transition MCP tool, read its schema file first.

After both verification runs finish and you know the overall result:

1. Read the schema files for `getTransitionsForJiraIssue` and `transitionJiraIssue`.
2. Resolve the correct `cloudId`.
3. Set the target Jira state:
   - `Failed` if either verification run failed.
   - `Passed` only if both verification runs passed.
4. Call `getTransitionsForJiraIssue` for the ticket and find the transition whose display name matches the target state exactly.
5. Call `transitionJiraIssue` with that transition ID.

If the target transition is not available for the issue, do not guess. Tell the user which state you tried to apply and that the transition was unavailable.

## Page Body Format

Use this body shape:

```markdown
# AMD VeeR Verification Loop

- Date: `<YYYYMMDD>`
- Jira ticket: `<JIRA-TICKET>`
- Overall result: `<passed|failed|mixed>`

## High-Level Results

| Program | Result | Toolchain Mode | Artifact Directory | Zip Filename |
| --- | --- | --- | --- | --- |
| hello_world | ... | canned hex fallback | ... | ... |
| branch_stress | ... | riscv64-unknown-elf-gcc | ... | ... |

## Notes

- Summarize the main pass/fail outcome in 2-4 bullets.
- If a run failed, include the first useful failure clue from `summary.md`.

## Attachments

- `<zip-name-1>`
- `<zip-name-2>`
```

## Attachment Upload

The Atlassian MCP in this workspace does not expose a dedicated Confluence attachment upload tool. After page creation, upload each zip with the Confluence REST attachment endpoint.

Load required variables from the local `.env` file at repo root:

```bash
set -a
source .env
set +a
```

Required variables in `.env`:

- `CONFLUENCE_BASE_URL`
- `CONFLUENCE_EMAIL`
- `CONFLUENCE_API_TOKEN`

Upload pattern:

```bash
curl -fsS \
  -u "$CONFLUENCE_EMAIL:$CONFLUENCE_API_TOKEN" \
  -H "X-Atlassian-Token: no-check" \
  -F "file=@${zip_path}" \
  -F 'minorEdit="true"' \
  "${CONFLUENCE_BASE_URL}/wiki/rest/api/content/${page_id}/child/attachment"
```

If `.env` is missing or any of these variables are unset, stop after creating the page and tell the user that attachment upload could not be completed.

If attachment upload returns 403 Forbidden, see **Atlassian API Reference** above for OAuth 2.0 (3LO) and `api.atlassian.com` URL construction.

## Response Pattern

When using this skill:

1. State that you are running the `hello_world` plus `branch_stress` publication loop.
2. Report both run results and both artifact directories.
3. Report the zip output paths.
4. Report the Confluence page title and URL.
5. Report the Jira ticket state you applied, or clearly say if the transition could not be completed.
6. If attachment upload was skipped or failed, say so clearly.
