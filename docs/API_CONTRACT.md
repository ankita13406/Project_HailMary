# API contract (v0.4)

Base URL `http://localhost:8000`. JSON everywhere except uploads (multipart). Money = whole rupees (int). Timestamps = ISO-8601 UTC strings.
✅ = implemented and tested. 🔜 = planned (owner, target day). Change this file when you change an endpoint.

## Enums
- `category`: `routine` | `safety`
- Finding `status`: `DRAFT`, `AUTO_APPROVED`, `PENDING_APPROVAL`, `APPROVED`, `DECLINED`, `CLARIFICATION_REQUESTED`, `BLOCKED_NEEDS_PHOTOS`,
  and after completion: `COMPLETION_INCOMPLETE`, `COMPLETION_REVIEW`, `ADDITIONAL_APPROVAL_PENDING`, `EXTRA_DECLINED`, `DOCUMENTED`
- `policy_outcome`: `NOT_EVALUATED` | `AUTO_APPROVE` | `ASK_CUSTOMER` | `BLOCK_NEEDS_PHOTOS`
- Evidence `stage`/`kind`: stage `finding` -> `finding_photo`, `finding_video`; stage `completion` -> `after_photo`, `removed_part_photo`, `video`
- Verification status: `Documentation Complete` | `Review Required` | `Additional Approval Required` | `Incomplete Submission`
- Audit `event_type`: `VISIT_CREATED`, `PROFILE_SET`, `PROFILE_UPDATED`, `FINDING_LOGGED`, `EVIDENCE_ADDED`, `POLICY_EVALUATED`,
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`, `ADVISOR_REPLY`, `ADVISOR_FOLLOW_UP`, `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`, `EXTRA_DECISION`, `SCOPE_CHANGE_APPROVED`

## ✅ Implemented
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{status, demo_mode, llm_configured, image_hashing}` (`image_hashing:false` means Pillow is missing and the reused-photo check is off) |
| POST | `/demo/reset` | Drop and reseed demo state, delete uploaded files. `{visit_id, status}` |
| GET | `/visits/{id}` | Visit, `profile`, `running_total_inr` (every approved amount, extras included), `findings[]` (each with its latest `verification` or null) |
| PUT | `/visits/{id}/profile` | Body (all optional): `spend_limit_inr`, `routine_auto_approve`, `replacement_requires_photos`. Audited. |
| POST | `/visits/{id}/findings` | Create a finding. `submit:false` -> `DRAFT` (use the upload flow below). `submit:true` (default) evaluates the policy at once (uses the `photo_count` stand-in; kept for tests/scripts). |
| POST | `/findings/{id}/evidence` | Multipart upload (see below). Only while `DRAFT` / `BLOCKED_NEEDS_PHOTOS` (stage `finding`). |
| GET | `/findings/{id}/evidence` | List evidence rows with `url` |
| GET | `/evidence/{id}/file` | The stored file, byte for byte |
| POST | `/findings/{id}/submit` | Run the consent policy using the evidence actually uploaded. 409 unless `DRAFT`/`BLOCKED_NEEDS_PHOTOS`. |
| POST | `/findings/{id}/completion` | Technician submits `{component_code?, actual_cost_inr, part_manufacturer, part_number, technician_confirmed}`. Completion photos are uploaded first (stage `completion`, kind `after_photo` / `removed_part_photo`). Runs the verification rules. Allowed from approved or already-submitted-but-open statuses; 409 otherwise (a `DOCUMENTED` finding is final). Returns `{finding, verification, completion}`. |
| GET | `/findings/{id}/completion` | Latest completion, latest verification and the completion evidence. Used by the report screen. |
| POST | `/findings/{id}/extra-decision` | Customer `APPROVE` / `DECLINE` the extra amount or changed work (only while `ADDITIONAL_APPROVAL_PENDING`, else 409). Approve adds the extra to the approved amount and re-checks the documents. Decline sets `EXTRA_DECLINED` and alerts the advisor; the technician may submit a corrected bill. |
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
 "sha256":"<64 hex chars of the exact file bytes>","phash":"a5e9633656523563","uploaded_at":"...","url":"/evidence/1/file",
 "exact_duplicate_of":[{"evidence_id":1,"repair_id":"RX-0001","same_finding":true}],
 "similar_images":[{"evidence_id":1,"repair_id":"RX-0001","stage":"finding","distance":0,"same_finding":true}]}
```
`exact_duplicate_of` lists earlier uploads with identical bytes; `similar_images` lists earlier images whose perceptual hash is within 5 bits (resized, re-saved or reused copies; `phash` is `null` for videos and undecodable files). Both are flags, not rejections. Evidence for stage `completion` is accepted while the finding is approved or open for correction.
Errors: 404 unknown finding · 409 evidence not allowed in the finding's current status · 413 file over 10 MB · 415 not a JPEG/PNG/WebP/MP4 (checked by file bytes, not extension; iPhone HEIC is rejected with a hint) · 422 empty file, bad stage/kind, or kind does not match the file (photo kind with a video, etc.).

### POST /findings/{id}/decision
Request `{"decision":"DECLINE","note":"optional"}` ->
`{"finding":{...},"escalated_to_advisor":true,"customer_message":"..."}`

### POST /findings/{id}/completion
Request `{"actual_cost_inr":2100,"part_manufacturer":"Brand X","part_number":"ABC123","technician_confirmed":true}` ->
```json
{"verification":{"status":"Additional Approval Required","extra_authorization_inr":300,
 "checks":{"repair_matches":true,"evidence_complete":true,"cost_matches":false,"part_documented":true,"no_duplicate_images":true},
 "reasons":["Final cost 2100 exceeds approved 1800 by 300; fresh customer authorization required."]},
 "finding":{"status":"ADDITIONAL_APPROVAL_PENDING"}}
```
Status precedence: Incomplete Submission > Additional Approval Required > Review Required > Documentation Complete. Every reason is listed.

### POST /findings/{id}/advisor-reply
Request `{"message":"Within the week.","reopen":false}` -> the finding (status `PENDING_APPROVAL` after a question; unchanged `DECLINED` after a follow-up unless `reopen` is true).

### GET /visits/{id}/audit/verify
`{"ok":false,"checked":2,"first_bad_seq":3,"reason":"entry content does not match its hash (entry was altered)"}`

## Day 5: repair record, ETA, simulation
### GET /visits/{id}/report
One call for the repair record screen. Read-only. Drafts are not listed.
```json
{"visit":{"id":"V-1001","customer_name":"...","vehicle":"..."},"disclaimer":"Documented, not independently certified. ...",
 "repairs":[{"repair_id":"RX-0001","title":"...","status":"DOCUMENTED","status_label":"Documentation Complete",
   "approved_amount_inr":1800,"actual_cost_inr":1800,"cost_difference_inr":0,
   "part":{"manufacturer":"Brand X","part_number":"ABC123"},
   "before_photos":[{"id":1,"url":"/evidence/1/file","sha256":"..."}],"after_photos":[...],"other_evidence":[...],
   "decisions":[{"actor":"customer","decision":"APPROVE","amount_inr":1800}],
   "verification":{"status":"Documentation Complete","checks":{...},"reasons":[...],"extra_authorization_inr":0}}],
 "totals":{"approved_total_inr":1800,"actual_documented_total_inr":1800,"documented_count":1,"open_count":0},
 "integrity":{"ok":true,"entries":12,"first_bad_seq":null,"statement":"..."},
 "eta":{...}}
```
`integrity` is recomputed on every call, so a tampered record shows `ok:false` and `first_bad_seq`.

### GET /visits/{id}/eta
`{"state":"on_track|waiting_customer|delayed|done|no_work","minutes":180,"ready_at":"ISO or null","headline":"On track: about 3 h to finish.","reasons":[...],"simulation":{"part_delayed":false,"customer_slow":false},"note":"An estimate from simple rules, not a promise."}`
Rules (no AI): per-component workshop minutes (brake pads 180, cabin filter 30, other 90) + 30 min per approval waiting; simulated part delay adds 24 h once (only if a replacement is pending); simulated slow customer adds 120 min (only if someone is waiting).

### POST /visits/{id}/simulate  (DEMO_MODE only, else 403)
Request `{"event":"part_delayed|part_arrived|customer_slow|customer_replied|clear"}` -> the new ETA. Recorded in the audit chain as `ETA_SIMULATION` and cleared by Reset. Notifies the customer and technician when the estimate changes.

## 🔜 Planned
| Method | Path | Notes |
|---|---|---|
| POST | `/findings/{id}/dispute` | Not built. Left out on purpose: it is outside the five demo scenes. |
