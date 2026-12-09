# AUTH-01 — identity authority consolidation: containment candidate

Status: PARTIAL / NO-GO for production or live trading.
Base: 82e260675f96300e4f7356520875f626af8adbab.
This branch is for review only. No production deployment or credential rotation was performed.

## Implemented
- Single ASGI policy in auth01_boundary.py. An explicit path allowlist and GET/HEAD only; no implicit public endpoints. Missing/malformed credential configuration fails closed. A single high-entropy opaque bearer is verified by SHA-256 digest with constant-time comparison. No JWT or legacy API key accepted by this boundary. It strips the bearer from downstream request headers. All WebSockets and non-allowlisted methods/paths are blocked.
- api/api_server.py: retired legacy token issuance and built-in account/signing defaults; the read-only user dependency consumes middleware-established principal. No new trade commands can be submitted through this HTTP ingress.
- trading_bot/dashboard/app.py, live_dashboard.py, survival_dashboard.py and trading_bot/gets/api.py: allowlisted monitoring APIs only; browser UI, command endpoints and WebSocket streaming are intentionally unavailable.
- trading_bot/api/rest_api.py and trading_bot/dashboard/web_dashboard.py: empty allowlists quarantine every HTTP path.
- Removed identified committed broker password values from deploy_azure.sh and both CLOUD_DEPLOYMENT_GUIDE.md copies. This is current-file cleanup only; credentials are still exposed in history and may exist elsewhere.

## Operating restrictions
Do not deploy this candidate to a live trading system. A running deployment might depend on the blocked emergency endpoints or unauthenticated probes. Provide an independent local operator emergency control before considering deployment. Do not put the bearer into source, URLs, logs, shell history, or agent environment variables. Use a high-entropy 32-byte random token encoded as unpadded URL-safe base64 (43 characters). Store only its lowercase 64-character SHA-256 digest in ALPHAALGO_OPERATOR_TOKEN_SHA256 for the API process. Keep the bearer in operator-controlled OS-backed storage. Rotate out of band and restart/reconfigure the process; this is a single-operator containment design, not a full session lifecycle. No token minting, refresh, MFA, or interactive browser login is supplied. Keep services private, use TLS, redact proxy logs, and do not expose the dashboard control plane publicly.

## Verification
Local standalone Python unittest run: 10/10 test methods passed, including multiple negative subcases. Source Git blob SHA 4e0f56442847d033ded6e9f638b2a37367510ff5 and test blob SHA ad03037efaf786e2d5a3f8a8fbd95758d41dab89 match the files fetched from this branch. Run from repository root:
    python -m unittest discover -s tests/security -p test_auth01_boundary.py -v
No full repository test suite, deployment, service startup, or network/broker integration test was executed. Seven wiring sites were read back and checked statically. Do not interpret isolated middleware tests as proof of route, runtime, agent or execution isolation.

## Remaining blockers (mandatory before qualification)
1. Operator must rotate exposed MT5 trading and investor credentials, investigate history and other copies, and enable secret scanning. No live credentials or account access are needed for automated tests.
2. Complete ingress inventory (including monitoring, reverse proxies, non-FastAPI listeners and legacy/archive launch paths); verify actual application entry points and every route with negative integration tests. Ensure emergency controls remain available via a separately authenticated local channel.
3. Enforce process/OS isolation: untrusted intelligence/research processes cannot read broker credentials, import a broker execution environment, modify governance, or access broker network egress. Use separate OS identities, Windows ACL/credential manager, and explicit IPC authorization. A Python class or warning is not a security boundary.
4. CanonicalExecutionService currently accepts external broker adapters and submits to them directly. Preserve the paper path and existing risk/shield checks; require independently authorized, single-use execution intents at an isolated broker gateway, bound to order, account, mode, risk decision, expiry and nonce. Validate replay/forgery, mislabeled paper adapters, direct calls and denial before broker invocation. Do not enable live mode. Preserve safety cancellation and reconciliation under independently scoped authority.
5. Replace shared agent signing defaults; bind all security-sensitive metadata, verify sender/capabilities at ingress, enforce replay rejection and isolate signing keys. Retire duplicate authentication implementations after dependency tracing.
6. Establish persistent identity/session lifecycle, MFA or OIDC, scoped service credentials, rate limits, audited provisioning and revocation. Repair encrypted vault key serialization and atomic rotation.
7. Run full mandatory qualification and independent review; no merge or deployment until approved.

## Acceptance decision
AUTH-01 containment: implemented and targeted unit tested.
AUTH-01 full production security boundary: NOT QUALIFIED. Master branch and runtime remain unchanged.
