# Workflow Run Summary — {{run_id}}

> Per-phase agent/MCP/artifact/approval/timestamp record for this workflow execution. Mirrors the JSON run log under `.github/workflow-runs/`.

| Phase | Agent Executed | MCP Used | Artifact Generated | Human Approval Status | Timestamp |
|---|---|---|---|---|---|
| 1. Requirements | requirements-analyst | Filesystem, Documentation | {{path}} | {{status}} | {{timestamp}} |
| 2. Architecture | architect | Filesystem, Documentation | {{path}} | {{status}} | {{timestamp}} |
| 3. Design Review | design-reviewer | Filesystem, Documentation | {{path}} | {{status}} | {{timestamp}} |
| 4. Implementation Plan | implementation-planner | Filesystem | {{path}} | {{status}} | {{timestamp}} |
| 5. Implementation | developer | Filesystem, GitHub | {{path}} | {{status}} | {{timestamp}} |
| 6. Implementation Review | code-reviewer | Filesystem, GitHub | {{path}} | {{status}} | {{timestamp}} |
| 7. Verification | test-engineer | Filesystem | {{path}} | {{status}} | {{timestamp}} |
| 8. Reporting | reporting-agent | Documentation | {{path}} | {{status}} | {{timestamp}} |
| 9. Confluence Publication | reporting-agent | Confluence | {{page list}} | {{status}} | {{timestamp}} |
| 10. Release | release-manager | GitHub, Filesystem | {{path}} | {{status}} | {{timestamp}} |

## Workflow Completion Status

**{{in_progress / completed / blocked}}**
