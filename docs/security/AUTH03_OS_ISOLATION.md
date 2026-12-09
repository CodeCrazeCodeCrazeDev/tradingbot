# AUTH-03 — OS isolation qualification checkpoint

Decision: PASS_LINUX_LAB_ONLY; AlphaAlgo release and live execution remain NO-GO.
Parent AUTH-02 candidate: 3da32b838d2c9d74e1fbee58eeb21bc5e5e0a948. No production runtime, Windows host accounts, firewall, broker connection or hardware keys modified. No new expenditure.

## Verified disposable lab
Run only in a disposable Linux environment with root/setuid permissions and no production secrets:
    python scripts/security/auth03_linux_lab.py

The runner creates temporary synthetic files, assigns five distinct unprivileged UID/GID pairs and one unknown identity (no permanent accounts), launches children with no supplementary groups, no effective/permitted/ambient capabilities, no_new_privs, isolated Python startup and a two-variable environment. Root-owned code is not writable by these identities. All private directories are 0700 and synthetic secret files 0600. The broker-role process exposes a local Unix socket and identifies clients by kernel SO_PEERCRED, not a caller-provided role. Requests use strict bounded JSON, duplicate-key rejection and a total receive deadline. A separate operator identity can request a persistent paper halt; no IPC resume or live-submit operation exists. This is a mock control path, not the deployed AlphaAlgo service.

Observed final result:
    {"checks":{"filesystem_permission_checks":90,"kernel_peer_identity_and_halt_checks":40,"protected_code_and_environment_checks":12},"hardware_attestation":"NOT_TESTED","network_egress":"NOT_TESTED","result":"PASS_LINUX_LAB_ONLY","windows":"NOT_TESTED"}

90 filesystem checks: 6 identities x 5 directories x read/open-for-write/create. 12 code/environment checks: 2 per identity. 40 IPC/state checks include role matrix, malformed/duplicate/spoofed/oversized requests, operator halt, no resume, restart persistence and missing-state failure. UID/group/capability assertions also executed; not included in 142 count. Initial oversized-message test failed because the kernel reset the connection; corrected test treats a reset on an oversized request as transport rejection, never acceptance. Final tested source blob: 6a7525dacae73f9d32fbba5b0753149d85f935c1 (verified by GitHub readback).
AUTH-01 and AUTH-02 standalone regression rerun: 23/23 unittest methods, 0.121 seconds, no observed resource warning; local blobs matched previously recorded Git hashes. Full repository integration suite NOT run. Network namespace creation was attempted in the disposable Linux environment and denied by its host policy (Operation not permitted); no network isolation claim.

## Target trust boundaries (design, not deployed)
| Role | Private authority | Must never possess |
| --- | --- | --- |
| Research/intelligence | Proposals and research data | Broker credentials, risk/governance signing keys |
| Risk | Risk evaluation and risk approval key | Governance key, broker credentials |
| Governance | Independently reviewed approval key | Risk key, broker credentials |
| Broker | Execution credential, pinned verifier public keys, replay ledger | Risk/governance private signing keys |
| Operator | Separate local halt-only authority | Automatic resume or implicit execution permission |

Trusted host administrator/OS remain in the TCB. A compromised broker role can modify its own lab state; the halt lab proves persistence against ordinary restart and unauthorized peers, not resistance to a malicious broker or host admin. No production code is wired to this lab. SO_PEERCRED validates connecting UID, not the whole process image, and shared-UID processes are not isolated. Broad socket connect access permits resource denial; production requires ACL-limited, separate emergency ingress and overload testing.

## Windows native qualification plan
1. Use a disposable test host or dedicated synthetic lab folder, not the live MT5 installation. An administrator creates six distinct non-admin local accounts, one per role including unknown. No shared account, shared writable interpreter/package path, admin membership or broad user-group access. Use distinct SIDs, separate profiles, restricted service logon and separate process launch credentials. Do not put credentials in command-line arguments, repo or shared environment.
2. Provision a fresh admin-owned synthetic lab directory with readable AUTH03_SYNTHETIC_ONLY marker containing AUTH03_SYNTHETIC_ONLY_V1, roles.json containing a mapping of the six names to their actual local SIDs, and protected-code.canary readable but not writable by role accounts. Create five child directories named research, risk, governance, broker, operator containing synthetic.secret canary files. Break inheritance for each private directory and allow only its role SID plus trusted SYSTEM/Administrators; verify the parent permits traversal but not modification of protected objects. Use synthetic content only; do not point the probe at real credential stores or production code.
3. From an administrator-controlled, read-only copy of scripts/security/auth03_windows_acl_probe.ps1, run the script separately under each of the six actual accounts with -Root pointing to the synthetic directory and -Role matching the assigned identity. Preserve each JSON output and exit status in an admin-controlled evidence directory. The probe tests effective OS file open/create rights and protected-code write access. It refuses admin identities and checks for selected credential environment-variable names without reading their values. The PowerShell probe has not been executed or parser-validated in this environment. File ACL pass alone is not isolation.
4. Production IPC must be native Windows named pipes with explicit DACLs and remote clients rejected. Authenticate using the impersonated client's Windows access token SID (not JSON role, process name or PID); revert impersonation before privileged work. Restrict operation schema and peer roles, pin verifier keys, bound message size/time and rate, test unauthorized connections, SID spoofing, restart, overload and emergency stop separately. This implementation is still pending.
5. Separate broker credential custody using a dedicated Windows user and OS-backed secret protection; prove other roles cannot decrypt, read process memory, inherit handles, edit protected interpreter/dependencies or open broker transport. Account isolation alone does not constrain outbound networking. Use independently enforced network policy, e.g. a verified restricted execution environment or dedicated service/network boundary; ordinary Python program-path firewall rules shared by all roles are insufficient. Verify actual egress denial before real credentials enter the system.
6. Hardware: inspect TPM availability and supported CNG key algorithms on the target host; confirm non-exportability and appropriate signing algorithm with AUTH-02 before choosing a provider. Do not assume TPM Ed25519 support or hypervisor availability. Hardware-backed keys, attestation, VBS/Hyper-V and hardware isolation remain unqualified.

## Acceptance and remaining work
Do not deploy or merge. Next gate: run native Windows probes, implement the named-pipe boundary and independent emergency path, then test process/handle/network/credential isolation with synthetic data. AUTH-04 independent signing services and protected key custody, credential rotation/history cleanup, full capital-path inventory, full integration suite and independent adversarial review remain mandatory. Neither the research architecture nor production/live execution is changed.
