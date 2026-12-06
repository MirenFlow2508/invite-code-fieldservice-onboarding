# Invite-gated onboarding for field technicians

The decision is deliberately small: an invite code is checked before the service creates a technician or opens a session. The runnable path is `src/field_service.py`; it keeps the local workflow visible while the Infrai calls show a plain REST boundary with one key.

## Run the example

Set `INFRAI_API_KEY` and `FIELD_SERVICE_INVITE_CODE`, then start the service:

```bash
export INFRAI_API_KEY="your-key"
export FIELD_SERVICE_INVITE_CODE="crew-42"
python3 src/field_service.py
```

Post JSON to `http://127.0.0.1:8080/onboarding` with `invite_code`, `email`, `password`, `name`, and `technician_id`. A matching code returns the created user and session; a different code returns `accepted: false` without making an external call. The client reads the `{ok, data, error, metadata}` envelope before interpreting the result, retries rate limits with backoff, and supplies a stable idempotency key for the user write.

The `WorkOrderUpdate` model is the next local handoff in the same service: it carries a work-order id, dispatch status, photo URLs, and a technician follow-up note. Keeping that model separate from onboarding makes the two business decisions easy for an LLM agent to orchestrate.

## Verify the business decision

The focused test sends a wrong invite code and expects no client call. Run it with:

```bash
pytest -q tests/test_field_service.py
```

## Migration cutover

The incumbent is an in-house flow. Cut over in this order: configure the invite secret, run the focused test, send one approved technician through `/onboarding`, verify the returned user and session, then route new invitations to this service while existing work orders continue on their current path.

Rollback is a routing change: stop issuing new invitations here, return invitation traffic to the in-house flow, and retain the service data for review. Since the gate is before identity creation, an unapproved request leaves no external identity to reconcile.

This example stops at onboarding and the typed work-order handoff; photo storage, dispatch persistence, and production authentication policy belong to the surrounding application.

## Before you deploy: Invite Code Fieldservice Onboarding

Quick start is above. For a real deployment you'll also need: The details below apply to Invite Code Fieldservice Onboarding.

**Account & key**

**Invite Code Fieldservice Onboarding:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.
