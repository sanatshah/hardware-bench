---
name: jira-investigator-workflow
description: Read a Jira issue and post structured investigation findings using the Atlassian MCP tools. Use when an investigator agent needs to fetch the failure context from Jira and report back its root-cause analysis as a comment.
---

# Jira Investigator Workflow

Use this skill to interact with Jira during a VeeR EH1 failure investigation.

## Prerequisites

You need two values, typically passed as template variables in the investigator prompt:

- **Jira cloud ID** (`{{JIRA_CLOUD_ID}}`): UUID or site URL identifying the Atlassian instance
- **Jira issue key** (`{{JIRA_ISSUE_KEY}}`): e.g., `HWV-42` or `DEMO-7`

## Step 1: Read the MCP Tool Schemas

Before calling any Atlassian MCP tool, read the JSON descriptor files to confirm parameter names:

```
/Users/sunny/.cursor/projects/Users-sunny-Projects-amd/mcps/plugin-atlassian-atlassian/tools/getJiraIssue.json
/Users/sunny/.cursor/projects/Users-sunny-Projects-amd/mcps/plugin-atlassian-atlassian/tools/addCommentToJiraIssue.json
```

This prevents argument mismatches. The schemas are small and worth reading every time.

## Step 2: Fetch the Issue

Call `getJiraIssue` with:

| Parameter | Value |
|---|---|
| `cloudId` | The Jira cloud ID |
| `issueIdOrKey` | The Jira issue key |
| `responseContentFormat` | `"markdown"` (easier to parse than ADF) |

Example call:

```json
{
  "server": "plugin-atlassian-atlassian",
  "toolName": "getJiraIssue",
  "arguments": {
    "cloudId": "<cloud-id>",
    "issueIdOrKey": "<issue-key>",
    "responseContentFormat": "markdown"
  }
}
```

From the response, extract:

- **Summary**: the one-line failure description
- **Description**: the full failure context (usually contains artifact paths, test name, exec.log tail)
- **Existing comments**: other investigators may have already posted findings — read them to avoid duplicating work and to build on their analysis

## Step 3: Investigate

Use the information from the Jira issue together with local artifact files and RTL source to perform your investigation. Refer to the companion skills:

- **exec-log-analysis**: parse `exec.log` for the first divergence
- **rtl-navigation**: find and trace signals in the design
- **artifact-inspection**: read the full artifact set from the run directory
- **cross-block-diagnosis**: trace failures that cross IP boundaries

## Step 4: Format Your Finding

Structure your Jira comment with these sections:

```markdown
## <Investigator Name> Finding

### Suspected Root Cause
<1-2 sentence summary of what is wrong and where>

### Evidence
- **First bad cycle/PC**: cycle <N>, PC <0xADDR>
- **Expected behavior**: <what should have happened>
- **Actual behavior**: <what happened instead>
- **Exec.log excerpt**: <3-5 relevant lines>

### RTL Location
- **File**: `<path relative to Cores-VeeR-EH1/design/>`
- **Signal(s)**: `<signal_name>`, `<signal_name>`
- **Line(s)**: <approximate line range if known>

### Why This Test Exposes It
<1-2 sentences explaining the specific condition in this workload>

### Recommended Fix
<the smallest, most targeted change to validate first>

### Confidence
<High / Medium / Low> — <brief justification>
```

## Step 5: Post the Comment

Call `addCommentToJiraIssue` with:

| Parameter | Value |
|---|---|
| `cloudId` | The Jira cloud ID |
| `issueIdOrKey` | The Jira issue key |
| `commentBody` | Your formatted finding (markdown string) |
| `contentFormat` | `"markdown"` |

Example call:

```json
{
  "server": "plugin-atlassian-atlassian",
  "toolName": "addCommentToJiraIssue",
  "arguments": {
    "cloudId": "<cloud-id>",
    "issueIdOrKey": "<issue-key>",
    "commentBody": "<your formatted finding>",
    "contentFormat": "markdown"
  }
}
```

## Coordination With Other Investigators

When multiple investigators run in parallel on the same Jira issue:

- **Read existing comments first** to see what other agents have already posted.
- If another investigator has already identified the root cause in your block, confirm or challenge their finding rather than duplicating it.
- If your investigation points to a different block as the true owner, say so clearly and name the investigator that should own it (e.g., "This is more likely an LSU forwarding issue — the LSU investigator should examine `lsu_stbuf.sv`").
- If your scope shows no anomaly, post a brief "cleared" comment so the triage coordinator knows your block is not implicated.

## Error Handling

- If `getJiraIssue` fails (wrong cloud ID, issue not found), report the error clearly and stop. Do not guess at the issue content.
- If `addCommentToJiraIssue` fails, retry once. If it fails again, write your finding to a local file at `<artifact_dir>/investigator-finding.md` as a fallback.
