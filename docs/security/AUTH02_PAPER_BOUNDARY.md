# AUTH-02 — Paper execution authorization containment

Status: experimental, NO-GO. Based on AUTH-01 candidate a06b7b67de68cb0b00cf5c6136305f6bf50fd843. Do not merge or deploy.

Implemented:
- auth02_execution_gate.py verifies two distinct Ed25519 public keys with domain-separated risk/governance signatures over canonical claims; the exact order hash, account, decision, risk and governance identifiers, nonce, scope, and <=60s lifetime are bound. Only paper scope is allowed.
- Explicitly provisioned SQLite ledger consumes nonce and account/order ID in one transaction before execution. Missing or corrupt ledger fails closed; uncertain consumed permits are not retried automatically. Connection closure was corrected after initial tests emitted a resource warning.
- CanonicalExecutionService rejects non-paper mode and all external adapters at construction, and checks mode/adapter at submit, cancel, status and reconcile. A verifier-provisioned instance refuses ordinary unsigned submit; signed paper submit consumes a permit. The default reference simulation remains usable without a verifier. This is not an OS sandbox; malicious code with access to the same interpreter can mutate internals.
- No live broker, signing service, production keys, actual broker credentials or network access were used.

Executed locally on Python 3.13: 23/23 standalone unittest methods passed (10 AUTH-01 + 13 AUTH-02), including 24 concurrent replay attempts with exactly one successful consumption. Final run: 0.131 seconds, no ResourceWarning observed. Git blobs match local tested files: AUTH-01 middleware 4e0f56442847d033ded6e9f638b2a37367510ff5; AUTH-01 tests ad03037efaf786e2d5a3f8a8fbd95758d41dab89; AUTH-02 gate abbb4ad8ad2a665563da11f75a1b599137a7242c; AUTH-02 tests b5d99ebf3ddeae6535e247c9d406de20d8ec728a.
Run from repo root:
    python -W error::ResourceWarning -m unittest discover -s tests/security -p 'test_auth0[12]*.py'
For standalone unit tests only, run each file separately with pattern test_auth01_boundary.py or test_auth02_gate.py. The full-repository service integration tests are authored but NOT executed; neither the full suite nor production ingress was exercised.

Intentional compatibility break: prior tests passing mock or legacy broker adapters to CanonicalExecutionService (including test_concrete_broker_bridge.py, test_wave3_broker_conformance.py, test_execution_service.py) are expected to conflict with strict reference-paper-only mode. Do not suppress or weaken those tests to obtain green status. Reconcile simulation adapter contract and production enforcement explicitly, rerun mandatory suite. Existing direct legacy broker callers are not contained by this service. No claim that risk or governance IDs are true approvals merely because a signature verifies: independent signer policy and key custody must be implemented.

Mandatory remaining gates: operator credential rotation and historical secret scanning; inventory of all executable capital paths and ingress; independent risk/governance signer services with pinned keys and protected configuration; ledger rollback/restore and crash reconciliation; OS-enforced separation of broker credentials, research identities, filesystem and network egress; authenticated local emergency stop; cross-process adversarial tests; agent message integrity and replay protection; full repo qualification and independent review. Live mode remains prohibited. Research and intelligence must never possess signing keys or broker credentials. No change to master or runtime.
