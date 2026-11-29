# API contract (v0.1)

Base URL `http://localhost:8000`. JSON everywhere. Money = whole rupees (int). Timestamps = ISO-8601 UTC strings.
✅ = implemented and tested on Day 1. 🔜 = planned (owner, target day). Change this file when you change an endpoint.

## Enums
- `category`: `routine` | `safety`
- Finding `status`: `AUTO_APPROVED`, `PENDING_APPROVAL`, `APPROVED`, `DECLINED`, `CLARIFICATION_REQUESTED`, `BLOCKED_NEEDS_PHOTOS`
  🔜 `COMPLETION_SUBMITTED`, `ADDITIONAL_APPROVAL_PENDING`, `DOCUMENTED`
- `policy_outcome`: `AUTO_APPROVE` | `ASK_CUSTOMER` | `BLOCK_NEEDS_PHOTOS`
- Verification status: `Documentation Complete` | `Review Required` | `Additional Approval Required` | `Incomplete Submission`
- Audit `event_type`: `VISIT_CREATED`, `PROFILE_SET`, `PROFILE_UPDATED`, `FINDING_LOGGED`, `POLICY_EVALUATED`,
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`; 🔜 `EVIDENCE_ADDED`, `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`

## ✅ Implemented
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{status, demo_mode}` |
| POST | `/demo/reset` | Drop and reseed demo state. Returns `{visit_id, status}` |
| GET | `/visits/{id}` | Visit, `profile`, `running_total_inr`, `findings[]` |
| PUT | `/visits/{id}/profile` | Body (all optional): `spend_limit_inr`, `routine_auto_approve`, `replacement_requires_photos`. Audited. |
| POST | `/visits/{id}/findings` | Technician logs a finding; policy engine decides. 201 + finding |
| POST | `/findings/{id}/decision` | Customer `APPROVE` / `DECLINE` / `ASK`. 409 if not awaiting a decision |
| GET | `/visits/{id}/notifications?audience=` | `customer` / `technician` / `advisor` |
| GET | `/visits/{id}/audit` | Ordered chain entries |
| GET | `/visits/{id}/audit/verify` | `{ok, checked, first_bad_seq, reason}` |
| POST | `/demo/tamper/{id}?seq=3` | DEMO ONLY: silently edits one audit entry (for the live tamper test) |

### POST /visits/{id}/findings
Request
```json
{"component_code":"BRAKE_PAD_FRONT","title":"Replace front brake pads",
 "technician_note":"Front brake pads worn below service limit.",
 "category":"safety","is_replacement":true,"estimated_cost_inr":1800,"photo_count":2}
```
(`photo_count` is a Day-1 stand-in for uploaded evidence; Day 2 replaces it with real uploads.)
Response 201
```json
{"id":2,"repair_id":"RX-0002","status":"PENDING_APPROVAL","policy_outcome":"ASK_CUSTOMER",
 "policy_reason":"Safety-related work always needs the customer's approval.","approved_amount_inr":null,
 "explanation":{"summary":"...","why_recommended":"...","if_delayed":"...","limits":"...","source":"fallback"},
 "...": "other finding fields"}
```
### POST /findings/{id}/decision
Request `{"decision":"DECLINE","note":"optional"}` ->
`{"finding":{...},"escalated_to_advisor":true,"customer_message":"..."}`

### GET /visits/{id}/audit/verify
`{"ok":false,"checked":2,"first_bad_seq":3,"reason":"entry content does not match its hash (entry was altered)"}`

## 🔜 Planned
| Method | Path | Owner / day | Notes |
|---|---|---|---|
| POST | `/findings/{id}/evidence` | C / Day 2 | multipart `file`, `stage` (`finding`\|`completion`), `kind` (`finding_photo`, `after_photo`, `removed_part_photo`, `video`). Stores SHA-256 (+ perceptual hash Day 4). Replaces `photo_count`. Audited with the file hash. |
| POST | `/findings/{id}/completion` | A / Day 4 | `{component_code, actual_cost_inr, part_manufacturer, part_number, technician_confirmed}`. Runs `verify_completion`; stores a verification record; if `Additional Approval Required` creates an extra-approval request for the difference. |
| POST | `/findings/{id}/extra-decision` | A / Day 4 | Customer approves/declines the extra amount. |
| GET | `/findings/{id}/report` | A / Day 5 | Original finding + evidence, decisions, completion, verification checks/reasons, audit entries. Feeds the before/after report screen. |
| POST | `/demo/simulate` | C / Day 5 | `{event:"PART_DELAYED"\|"CUSTOMER_SLOW"}` -> updates ETA notification. |
