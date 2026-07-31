---
description: "Publish exactly four documents to Confluence via the real mcp-atlassian Confluence MCP integration, after receiving explicit human confirmation. Records page_id, page_url, published_at, and publication_status per page."
agent: "reporting-agent"
---
With the three reporting summaries already drafted and after the user has explicitly confirmed publication:

1. Publish the following **four documents** to the configured Confluence space via the Confluence MCP ([.github/mcp/confluence-mcp.json](../mcp/confluence-mcp.json), server invoked as `python -m uv tool run mcp-atlassian`):
   - **Verification Report** — sourced from `.github/artifacts/verification/verification-report.md`
   - **Review Findings** — sourced from `.github/artifacts/code-review/review-findings.md`
   - **Execution Summary** — sourced from `.github/artifacts/reporting/execution-summary.md`
   - **Workflow Run Summary** — sourced from `.github/artifacts/reporting/workflow-run-summary.md`
2. For each page, record the following metadata in `.github/workflow-runs/<run_id>-confluence-publication.json`:
   ```json
   {
     "run_id": "<Workflow Execution ID>",
     "published_at": "<UTC ISO 8601 timestamp>",
     "pages": [
       {
         "title": "<page title>",
         "source_artifact": "<path to source .md file>",
         "page_id": "<Confluence page ID returned by the MCP>",
         "page_url": "<full browser URL to the created page>",
         "publication_status": "published | failed | skipped"
       }
     ]
   }
   ```
3. If the user has not confirmed, record `publication_status: skipped` and write `page_id: null`, `page_url: null` rather than publishing.
4. If any page fails, record `publication_status: failed` with the error message; do not silently continue to the next page.
