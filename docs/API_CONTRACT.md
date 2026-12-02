# API contract (v0.3)

Base URL `http://localhost:8000`. JSON everywhere except uploads (multipart). Money = whole rupees (int). Timestamps = ISO-8601 UTC strings.
✅ = implemented and tested. 🔜 = planned (owner, target day). Change this file when you change an endpoint.

## Enums
- `category`: `routine` | `safety`
- Finding `status`: `DRAFT`, `AUTO_APPROVED`, `PENDING_APPROVAL`, `APPROVED`, `DECLINED`, `CLARIFICATION_REQUESTED`, `BLOCKED_NEEDS_PHOTOS`
  🔜 `COMPLETION_SUBMITTED`, `ADDITIONAL_APPROVAL_PENDING`, `DOCUMENTED`
- `policy_outcome`: `NOT_EVALUATED` | `AUTO_APPROVE` | `ASK_CUSTOMER` | `BLOCK_NEEDS_PHOTOS`
- Evidence `stage`/`kind`: stage `finding` -> `finding_photo`, `finding_video`; stage `completion` -> `after_photo`, `removed_part_photo`, `video`
- Verification status: `Documentation Complete` | `Review Required` | `Additional Approval Required` | `Incomplete Submission`
- Audit `event_type`: `VISIT_CREATED`, `PROFILE_SET`, `PROFILE_UPDATED`, `FINDING_LOGGED`, `EVIDENCE_ADDED`, `POLICY_EVALUATED`,
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`, `ADVISOR_REPLY`, `ADVISOR_FOLLOW_UP`; 🔜 `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`

## ✅ Implemented
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{status, demo_mode, llm_configured}` |
| POST | `/demo/reset` | Drop and reseed demo state, delete uploaded files. `{visit_id, status}` |
| GET | `/visits/{id}` | Visit, `profile`, `running_total_inr`, `findings[]` |
| PUT | `/visits/{id}/profile` | Body (all optional): `spend_limit_inr`, `routine_auto_approve`, `replacement_requires_photos`. Audited. |
| POST | `/visits/{id}/findings` | Create a finding. `submit:false` -> `DRAFT` (use the upload flow below). `submit:true` (default) evaluates the policy at once (uses the `photo_count` stand-in; kept for tests/scripts). |
| POST | `/findings/{id}/evidence` | Multipart upload (see below). Only while `DRAFT` / `BLOCKED_NEEDS_PHOTOS` (stage `finding`). |
| GET | `/findings/{id}/evidence` | List evidence rows with `url` |
| GET | `/evidence/{id}/file` | The stored file, byte for byte |
| POST | `/findings/{id}/submit` | Run the consent policy using the evidence actually uploaded. 409 unless `DRAFT`/`BLOCKED_NEEDS_PHOTOS`. |
| POST | `/findings/{id}/decision` | Customer `APPROVE` / `DECLINE` / `ASK` (`note` = the question, max 500 chars). 409 if not awaiting a decision |
| GET | `/findings/{id}/decisions` | Decision history: `{actor (customer/system/advisor), decision, amount_inr, note, created_at}` |
| POST | `/findings/{id}/advisor-reply` | Advisor answers a customer question (`CLARIFICATION_REQUESTED` -> `PENDING_APPROVAL`) or follows up on a declined safety repair (`reopen:true` -> `PENDING_APPROVAL`). Body `{message, reopen}`. 409 if there is nothing to reply to. Notifies the customer, audited. |
| GET | `/visits/{id}/notifications?audience=` | `customer` / `technician` / `advisor` |
| GET | `/visits/{id}/audit` | Ordered chain entries |
| GET | `/visits/{id}/audit/verify` | `{ok, checked, first_bad_seq, reason}` |
| POST | `/demo/tamper/{id}?seq=3` | DEMO ONLY: silently edits one audit entry (for the live tamper test) |

### Technician flow (Day 2)
1. `POST /visits/V-1001/findings` with `"submit": false` -> finding with `status:"DRAFT"` and an `explanation` (AI or template).
2. `POST /findings/{id}/evidence` multipart form: `file`, `stage` (default `finding`), `kind` (default `finding_photo`).
3. `POST /findings/{id}/submit` -> policy outcome: `AUTO_APPROVED`, `PENDING_APPROVAL` or `BLOCKED_NEEDS_PHOTOS` (add a photo, submit again).

### POST /findings/{id}/evidence
Response 201
```json
{"id":1,"finding_id":1,"stage":"finding","kind":"finding_photo","filename":"brake.png",
 "sha256":"<64 hex chars of the exact file bytes>","uploaded_at":"...","url":"/evidence/1/file",
 "exact_duplicate_of":[{"evidence_id":1,"repair_id":"RX-0001","same_finding":true}]}
```
`exact_duplicate_of` lists earlier uploads with identical bytes (this or another finding). It is a flag, not a rejection.
Errors: 404 unknown finding · 409 evidence not allowed in the finding's current status · 413 file over 10 MB · 415 not a JPEG/PNG/WebP/MP4 (checked by file bytes, not extension; iPhone HEIC is rejected with a hint) · 422 empty file, bad stage/kind, or kind does not match the file (photo kind with a video, etc.).

### POST /findings/{id}/decision
Request `{"decision":"DECLINE","note":"optional"}` ->
`{"finding":{...},"escalated_to_advisor":true,"customer_message":"..."}`

### POST /findings/{id}/advisor-reply
Request `{"message":"Within the week.","reopen":false}` -> the finding (status `PENDING_APPROVAL` after a question; unchanged `DECLINED` after a follow-up unless `reopen` is true).

### GET /visits/{id}/audit/verify
`{"ok":false,"checked":2,"first_bad_seq":3,"reason":"entry content does not match its hash (entry was altered)"}`

## 🔜 Planned
| Method | Path | Owner / day | Notes |
|---|---|---|---|
| POST | `/findings/{id}/completion` | A / Day 4 | `{component_code, actual_cost_inr, part_manufacturer, part_number, technician_confirmed}` plus completion evidence (`after_photo`). Runs `verify_completion`; stores a verification record; if `Additional Approval Required` creates an extra-approval request for the difference. Perceptual image hashes (C) feed `prior_image_hashes`. |
| POST | `/findings/{id}/extra-decision` | A / Day 4 | Customer approves/declines the extra amount. |
| GET | `/findings/{id}/report` | A / Day 5 | Original finding + evidence, decisions, completion, verification checks/reasons, audit entries. Feeds the before/after report screen. |
| POST | `/demo/simulate` | C / Day 5 | `{event:"PART_DELAYED"\|"CUSTOMER_SLOW"}` -> updates ETA notification. |
