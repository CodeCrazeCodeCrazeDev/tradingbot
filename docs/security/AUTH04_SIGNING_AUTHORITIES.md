# AUTH-04 — Independent signing authorities: synthetic Linux checkpoint

Decision: PASS_SYNTHETIC_LINUX_ONLY. Production and live execution remain NO-GO.
Parent AUTH-03: b569afe0dc0b3fe22838786951e7f004661ce982.
No deployment, MT5 connection, actual credentials, hardware keys, or spending.

## Reproduction
In a disposable Linux root/setuid-capable environment with Python and cryptography installed, from a reviewed trusted checkout:
    python scripts/security/auth04_signer_lab.py
The script refuses normal non-root execution and optimized Python assertions. It uses temporary synthetic role UIDs/GIDs (61101–61106), clears supplementary groups and capabilities, enforces no_new_privs and launches isolated Python child interpreters. No permanent user accounts are created. No production data should be present in the lab. It uses local Unix sockets only; network egress confinement is NOT established.

Final observed output:
    {"checks": {"execution": 7, "key_and_policy": 36, "peer_and_policy": 26}, "hardware": "NOT_TESTED", "live": "DISABLED", "result": "PASS_SYNTHETIC_LINUX_ONLY", "windows": "NOT_TESTED"}

The tested lab blob is ab984741c61a0b5881049df046cf0a42209d4fc0, verified by GitHub readback. It imports the unchanged AUTH-02 verifier blob abbb4ad8ad2a665563da11f75a1b599137a7242c. Earlier attempts timed out with repeated cold process launches; the successful run batches client checks per identity. Interrupted lab directories and synthetic keys were removed. The 69 count comprises 36 permission checks, 26 peer/approval checks, and 7 verifier checks (including missing-ledger noncreation). It is not a count of independent test methods.
AUTH-01/02 standalone regression: 23/23 unittest methods passed, 0.126 seconds. Local blobs match the previously recorded AUTH-01/02 Git hashes. AUTH-03 and full integration suites were not rerun in this turn.

## Boundary
Risk and governance each generate a separate Ed25519 key under their own unprivileged UID. Raw synthetic private key files are mode 0600 in role-owned 0700 directories. No private key is returned by the IPC API. Root-owned read-only public keys and approval fixtures are pinned for the laboratory. A broker-role client authenticates the signer UID with SO_PEERCRED; each signer independently authenticates the broker UID. Other roles cannot receive signatures even for a fixture that would otherwise qualify. Bounded JSON rejects duplicate fields; exact fixture matching prevents requester-supplied approval claims from being accepted on their own. Risk independently checks a synthetic quantity/price ceiling. Governance has a separate fixture allowlist. The broker UID verifies both domain-separated signatures using the existing AUTH-02 gate and consumes a single-use nonce/order identifier in the SQLite ledger. The positive test is authorization consumption only; no order adapter is invoked.

Verified: owner-only key reads; all role identities denied writes to protected approval records and pinned public keys; caller UID checks for both signers; risk-only and governance-only approvals cannot satisfy the other signer; synthetic risk ceiling; live scope and tampered requests denied; duplicate keys rejected; signature substitution/swapping and altered scope denied by verifier; valid pair accepted; replay denied; missing ledger denies without recreating it.

## Limits and next acceptance gates
- Common trusted administrator provisions both synthetic approval lists; independent evaluation of real risk and governance decisions is not implemented. The signer is a laboratory protocol, not a production authority. There is no claim of independent human approvals.
- Raw private key custody is protected by Linux discretionary access controls only, not hardware non-exportability. Same-UID compromise, privileged host administration, key rotation/revocation, memory theft, rollback and production signing audit remain unqualified. The socket connect permissions are intentionally broad to test peer rejection; denial-of-service and resource exhaustion remain open.
- Native Windows ACLs, named-pipe identity, process isolation, network confinement and TPM/CNG algorithm support remain outstanding. Do not assume TPM supports Ed25519. Use protected production signer code and independent service identities, bind genuine risk/shield decisions, add audited key epochs and revocation with fail-closed validation, and verify the target host with synthetic data before real secrets enter it.
- AUTH-05 agent message authentication must remove default shared signing keys, bind every security-sensitive field, enforce identity/capability policy and durable replay protection at actual ingress. Do not treat agent messages as execution permits.
- Full capital-path inventory, AUTH-01/02 compatibility/integration qualification, OS isolation, independent emergency controls, operator credential rotation/history cleanup and independent security review remain required.

No production code wiring or master changes in AUTH-04; draft review only.
