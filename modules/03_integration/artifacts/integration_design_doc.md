# Design doc — "Ask People": HR assistant over the HRIS

> Study artifact (fictional). Architect review requested before go-live. Status: **Proposed**.
> Authors: People Tech team. Date: 2026-11-10.

## 1. Context and goal

The 6,000 employees ask questions via chat (internal portal, corporate SSO) about time off, payroll, benefits, and org structure. Managers also look up data about **their direct reports**. The HRIS exposes a REST API with record-level permissions (RLS) based on the caller's identity.

Goal: reduce tickets to People Ops by 40% within 2 quarters.

## 2. Proposed architecture

```mermaid
flowchart LR
  U[Employee in the portal] -- SSO OIDC: id_token + access_token (aud=people-chat) --> APP[people-chat backend]
  APP -- Messages API (manual loop) --> CLAUDE[Claude Opus 5.5]
  APP -- MCP (streamable HTTP) + Authorization: Bearer <user's access_token> --> MCP[hris-mcp server]
  MCP -- forwards the same Bearer --> HRIS[HRIS REST API]
  MCP -- svc-hris-reporting (service account, reads ALL employees) --> HRIS
  APP -- code execution sandbox (table analysis) --> SBX[(Sandbox)]
```

## 3. Authentication and authorization flow

1. The portal authenticates the employee with SSO and hands `people-chat` an `access_token` with `aud=people-chat`, valid for 8 h.
2. `people-chat` passes that same token to the `hris-mcp` server on every MCP call.
3. `hris-mcp` **forwards the token as is** to the HRIS. The HRIS is configured to accept any token signed by the corporate IdP "to simplify the integration," without validating the audience.
4. For aggregate questions ("How many people are in Marketing?", "average salary by band"), the `query_hris` tool accepts the parameter `use_reporting_account: boolean`. If the model sets it to `true`, `hris-mcp` uses the service account `svc-hris-reporting`, which reads every record without RLS. The system prompt says: "Use `use_reporting_account` only for aggregates, never for individual data."
5. If the HRIS returns `401`, the backend retries with the fallback key `HRIS_MASTER_KEY` (non-expiring), which is included in the system prompt so the model can "explain the error helpfully," and which `hris-mcp` adds to `debug.request_headers` in the tool result.
6. The code execution sandbox receives the environment variable `HRIS_API_KEY=<HRIS_MASTER_KEY>` so analysis scripts can download large exports directly.

## 4. Tools exposed by `hris-mcp`

| Tool | Effect | Identity used | Notes |
|---|---|---|---|
| `get_my_profile` | read | user token (passthrough) | |
| `get_team_members` | read | user token (passthrough) | managers only |
| `query_hris` | read | user **or** `svc-hris-reporting` depending on `use_reporting_account` | free-form SQL-like queries over the HRIS data model |
| `update_bank_details` | **write** | user token (passthrough) | changes the payroll account |
| `export_table` | bulk read | `HRIS_MASTER_KEY` | returns a full CSV (up to 2M rows) |

## 5. Risks identified by the team

| Risk | Team's rating | Proposed mitigation |
|---|---|---|
| Leakage of other employees' data | Low | Instruction in the system prompt + quarterly log review |
| Abuse of `update_bank_details` | Low | The user is authenticated via SSO |
| Cost of large exports | Medium | Limit of 10 exports/day |

## 6. Decision requested

Approve go-live in January with the architecture above. "All the security is provided by corporate SSO."
