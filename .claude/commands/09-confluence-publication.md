---
description: "Publish exactly four documents to Confluence via the real mcp-atlassian Confluence MCP integration, after receiving explicit human confirmation. Records page_id, page_url, published_at, and publication_status per page."
---
Invoke the `reporting-agent` subagent (via the Task tool). With the three reporting summaries already drafted and after the user has explicitly confirmed publication:

1. Validate Confluence configuration before publishing:
  - Load server settings from `mcp-config.json`.
  - Confirm `confluence-mcp` exists and includes required env keys.
  - Resolve and verify non-empty values for `CONFLUENCE_URL`, `CONFLUENCE_USERNAME`, `CONFLUENCE_PERSONAL_TOKEN`, and `CONFLUENCE_SPACE`.
  - If validation fails, record `publication_status: skipped` with the validation error and stop publication.
2. Publish the following **four documents** to the configured Confluence space via the Confluence MCP (server invoked as `python -m uv tool run mcp-atlassian`). For each document, first search the space for a page with that exact title:
   - **Verification Report** — sourced from `verification-report.md` content
   - **Review Findings** — sourced from `review-findings.md` content
   - **Execution Summary** — sourced from `execution-summary.md` content
   - **Workflow Run Summary** — sourced from `workflow-run-summary.md` content

   - If no page with that title exists, create it.
   - If a page with that title already exists, update it in place — this must preserve the page's existing version history (Confluence versions updates automatically; never delete and recreate).
3. For each page, record the following metadata in `workflow-runs/<run_id>-confluence-publication.json`:
   ```json
   {
     "run_id": "<Workflow Execution ID>",
     "published_at": "<UTC ISO 8601 timestamp>",
     "pages": [
       {
         "title": "<page title>",
         "content": "<inline page content>",
         "page_id": "<Confluence page ID returned by the MCP>",
         "page_url": "<full browser URL to the page>",
         "action": "created | updated",
         "publication_status": "published | failed | skipped"
       }
     ]
   }
   ```
4. If the user has not confirmed, record `publication_status: skipped` and write `page_id: null`, `page_url: null` rather than publishing.
5. If any page fails, record `publication_status: failed` with the error message; do not silently continue to the next page.

**Human approval checkpoint (mandatory):** this command must not run without explicit human confirmation immediately prior — enforced by the `approval-checkpoint` hook.
