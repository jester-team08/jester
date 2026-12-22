# API contract (First Increment)

The machine-readable contract is `contract/openapi.json`, generated from FastAPI with
`make contract`, which also regenerates `frontend/lib/api/schema.d.ts`. CI fails when either
file is out of date (SDD-IT-SET-09). This page is the human summary.

All paths start with `/api/v1`. JSON uses camelCase. Enum values are identifiers
(`non_binary`, `tech_native`); the database stores the SDD values (`non-binary`, `tech-native`).

| Method | Path | Does |
|---|---|---|
| GET | `/me` | Current user, workspaces (`individual` / `team`, with `defaultProjectId`), `demoMode` |
| POST | `/demo/reset` | Reloads demo data D0 and D1 (only when `DEMO_MODE=true`) |
| GET, POST | `/workspaces/{workspaceId}/personas` | Library of that workspace; Build persona (201 or 422) |
| POST | `/workspaces/{workspaceId}/personas/generate` | `{count, existingPersonaIds}` → generated personas for a test that is not saved yet |
| GET, PUT, DELETE | `/personas/{personaId}` | Read, edit (same checks as build), delete (also removes it from its tests) |
| POST | `/personas/{personaId}/duplicate` | Copy "Name (copy)" in the same library |
| POST | `/personas/{personaId}/share-to-team` | `{teamWorkspaceId}` → copy in the team library |
| POST | `/personas/{personaId}/save-to-library` | `{workspaceId}` → a generated persona joins the library; one that is already in another library → 422 `already_in_library` |
| GET | `/personas/{personaId}/using-tests` | `[{testId, name}]` for the delete confirmation; only tests of the user's own workspaces |
| GET, POST | `/workspaces/{workspaceId}/tests` | Test list (summaries); create from a test definition |
| GET, PUT, DELETE | `/tests/{testId}` | Read, edit (same checks as create), delete |
| POST | `/tests/{testId}/duplicate` | Copy "Name (copy)" without the login credentials |
| PUT | `/tests/{testId}/personas` | `{personaIds}`; more than 10 → 422 `persona_limit` |
| POST | `/tests/{testId}/personas/generate` | `{count}` → personas added to the saved test |
| DELETE | `/tests/{testId}/personas/{personaId}` | Removes one persona from the test |
| PUT, DELETE | `/tests/{testId}/credentials` | `{username, password}`; responses carry only `maskedPassword` |
| POST, DELETE | `/tests/{testId}/allowed-domains[/{host}]` | `{host}` → 201 or 422 with the reason code |
| PUT | `/tests/{testId}/settings` | `{formSubmission, extraCoverage, videoRecording}` → settings and `notes` |
| POST, DELETE | `/tests/{testId}/fixture-files[/{fileName}]` | Multipart upload → `{fileName, sizeBytes}` or 422 with the reason |
| POST | `/tests/{testId}/start` | Target URL check → `{status: passed / warning / refused, httpStatus, reasonCode}` |

## Errors, the same everywhere

- `422 {"error":"validation","invalidFields":["name","openness","age"]}`: every invalid field at once.
  A wrong JSON type counts as an invalid value (`true` or `"30"` is not a number), and so does text
  with a null character. An unreadable body gives `["body"]`.
- `422 {"error":"refused","code":"persona_limit","maxAllowed":10}`. Codes: `persona_limit`,
  `too_many_to_generate`, `executable_file`, `file_too_large`, `fixture_limit`,
  `duplicate_file_name`, `empty_file`, `invalid_file_name`, `host_has_scheme_port_or_path`,
  `invalid_host`, `already_allowed`, `not_in_library`, `already_in_library`, `running_execution`.
- `404 {"error":"not_found"}`: not found, not yours, or not a valid id, with the same answer
  (SRS-NFR-SEC-03).
- `405 {"error":"http","status":405}`: the path exists, but not with this method.
- `500 {"error":"internal","referenceId":"ERR-7F3K2"}`: details only in the log (SRS-NFR-ERR-01).

Target URL check reason codes: `ok`, `client_error`, `server_error`, `timeout`, `dns`,
`connection`, `tls`, `private_address`, `local_test`, `invalid_url`.

## Demo

With `DEMO_MODE=true`, the header `X-Demo-Account: demo | empty` chooses the demo account
(data set D1) or the empty demo account (D0). Without it, the demo account is used.
