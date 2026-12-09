# AUTH-07 — Emergency intervention and offline disaster recovery

Decision: VERIFIED_STANDALONE / INTEGRATION_NOT_QUALIFIED / RELEASE_NO_GO.
Parent AUTH-06: d4dad3961afbb9f09be1384fb92a6e4034cf9f11.
Paper-only candidate. No broker access, credential changes, live orders, deployment, master changes or additional expenditure.

## Implemented candidate

- auth07_recovery.py: an operator-signed, domain-separated Ed25519 READY lease is valid for at most 60 seconds, pinned to a configured session and public key. Missing, corrupt, expired, future-dated, forged, wrong-owner, symlink or writable-by-others state is denied. The trusted operator can replace the file with signed HALTED state using atomic rename and file/directory fsync. No resume or renewal operation is exposed; initial provisioning refuses to overwrite any existing file. This is deliberately restrictive, not an unattended trading service.
- CanonicalExecutionService requires a configured EmergencyGate before any new paper submission, including signed permit consumption and immediately before calling the reference adapter. Status, cancellation and reconciliation remain separate from new order submission. Existing simulations without provisioned operator lease will intentionally fail. The integration test is authored, not executed. Direct legacy broker callers remain outside this boundary.
- Encrypted logical snapshot of AUTH-02 consumed ledger rows: SQLite consistent read transaction and integrity check, schema/duplicate validation, AES-256-GCM with snapshot-bound associated data, exclusive backup creation and fsync. Recovery requires independent expected SHA-256 digest and correct key/snapshot ID; it returns rows for offline review, never recreates or replaces the active ledger. Reconciliation compares account/order ID, order digest and terminal receipt status; missing, mismatched, unknown or unexpected receipt denies a matched result. Duplicate receipts are rejected. Even matched results never authorize automatic retry or resume.
- Global halt suspends canonical submission authority even if risk/governance signatures remain valid. This is not individual cryptographic key revocation or provider credential revocation. Independent custodian action is still required.

## Verified evidence

Python 3.13.5 / cryptography 46.0.4 on disposable Linux.
- 13/13 recovery tests passed under disposable root lab (2.477s final run), including separate UID 65534 process denied deletion and overwrite of root-owned operator state before and after halt. That test proves file protection, not isolation of a real broker process.
- Additional crash test passed under nobody: subprocess abrupt os._exit before commit rolls back insert; after commit retains consumed permit; encrypted backup/recovery preserves result; missing execution receipt remains unresolved.
- Combined AUTH-01/02/05/06/07 standalone regression: 66 discovered, 65 passed, 1 skipped (root-only identity test, passed separately), 0 failed, 2.288s. Earlier AUTH-06 fixture leaked SQLite connections; corrected test-only resource closure and reran with ResourceWarning enabled. Benign Git configuration permission warnings remain.
- Git readback matched tested blobs: auth07_recovery.py d4792a5ee5cf508082982a2afc4a1ca0f8190ff4; test_auth07_recovery.py 4dbedf6a58381b410ef52a5917cbcfb0b2014542; test_auth07_crash.py d2241bec044eb7d5d92a57420bcd76f93102a83b; revised test_auth06_vault.py 4712ddc1f8f84eb862cc076eae61365867bbd98f.
- AUTH-03/04 labs not rerun; full application and service integration not executed. No production startup or real account tests.

## Emergency operating protocol (not deployed)

1. Independent operator halts execution and disables broker access via provider-supported controls if compromise is suspected. Never rely exclusively on the dashboard or a compromised process. Preserve independent access to position management and cancellation; a halt does not flatten positions or cancel pending orders.
2. Risk/governance/agent key custodians independently revoke or rotate affected keys and update verifier trust configuration. AUTH-05 registry disable and AUTH-06 vault revoke are local prototype mechanisms; they are not wired into emergency coordination. Operator must rotate actual exposed MT5 credentials at the provider, including investor password as applicable. Do not put real values in source or chat.
3. Freeze and preserve evidence. Take a trusted independent venue snapshot, compare receipts against consumed permits and other independent records, investigate all gaps including post-backup activity. Do not resubmit ambiguous orders. Do not restore a stale replay ledger.
4. Recovery requires independently authenticated checkpoint, separate backup-key custody, known-good code/configuration, trusted fresh session, explicit human approval and independent qualification. This implementation deliberately has no resume API; operator-controlled reprovisioning and recovery ceremony remain unimplemented.

## Remaining security limits

POSIX-only; Windows deliberately unsupported. Control directory and its ancestors, verifier configuration, session, clock and operator key must be protected independently. Operator/host compromise, rollback of a still-valid signed lease, same-process bypasses, external direct broker calls, power-loss durability, halt-versus-in-flight submission race, malicious receipt sources, denial of service, external checkpoint freshness, off-host backup custody, full vault restore and authenticated venue reconciliation remain unqualified. This is a synchronous submission check, not an external broker transport cutoff; a compromised execution process can ignore it. No guarantee of immediate cancellation or position liquidation. Backup is a logical consumed-permit export only, not full system disaster recovery.
AUTH-08 must prioritize full integration and actual trust-boundary qualification over additional prototypes, including the intentionally broken AUTH-05 action ingress and AUTH-02/07 simulation compatibility, actual provider credential rotation, history scan and native Windows isolation. Do not merge or deploy.
