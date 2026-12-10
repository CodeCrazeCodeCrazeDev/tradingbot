# AUTH-08-R3 — full-checkout qualification checkpoint

Decision: RELEASE_NO_GO / PINNED_TREE_ENUMERATED / FULL_CHECKOUT_BLOCKED.
Frozen baseline under test: 3e61be697a8dec59400ce9fb6bc8c3daf5cee620 (R2).
Root Git tree: f579456ccc07c01991b89217b2d6e234aacef81a. AUTH08_ACCEPTANCE_V1.md unchanged.
R3 is evidence/tooling only; no runtime security boundary change, production modification, paid infrastructure, real credential use or live order.

## Verified inventory
Authenticated Git commit API binds baseline to root tree; recursive tree API returned truncated=false, 12,389 entries (11,235 blobs, 1,153 directories, 1 gitlink), 9,706 unique blob IDs and 260,512,553 tracked blob bytes. 8,969 Python paths: 1,737 under _archive/_quarantine, 3,560 non-archived test paths, 3,672 non-archive/non-test paths, classified by filename/path only. 259 non-archive/non-test priority filename candidates (broker/execut/order/connector/kill_switch/live_trad/position); 61 Python files in architecture/foundation/security directories under the stated path filter, 9 root test files. See AUTH08_R3_TREE_INVENTORY.json for pinned path/blob identities, classification, symlink and gitlink. No CODEOWNERS found. This is complete filename enumeration, NOT complete source inspection, classification or runtime reachability. R2's 23 confirmed candidate broker-call sites remain unresolved. The OpenJarvis submodule and symbolic link require separate scope review; do not trust or follow them automatically.

## Qualification tooling
auth08_r3_inventory.py reads committed Git objects, verifies Git blob hashes for selected source formats, parses Python without importing it, records literal call names, simple aliases, dynamic-loading and transport candidates, lexical shell/config references, parser failures and submodule/symlink gaps. Paths, fixed symbol labels and line numbers only; no source text or secret values printed. Unknown formats are counted as uninspected. Static triage can over/under-count; flow-insensitive aliases, dynamic dispatch, HTTP/RPC indirection, binary content, external dependencies and actual reachability remain manual/runtime review. A zero exit code is only successful triage with no explicit gaps, never release approval.
Executed locally against a disposable synthetic Git repository: 1/1 test passed (0.093s) with ResourceWarning enabled; tested committed-vs-working-tree distinction, alias call, getattr string, archived file, PowerShell lexical hit, malformed Python and symlink gap. Git blob hashes independently matched readback: auth08_r3_inventory.py 5feac53b08052e1e337eb554ce15a811dbcbea1b; test_auth08_r3_inventory.py 9a76676f26fe359a6b9e2eaa1457edd1588f67cc. No full candidate source scan performed.

## Full checkout and mandatory test procedure
Fresh local git ls-remote failed: Could not resolve host github.com. Container /mnt/data had no repository checkout before this cycle. Connector fetch provides individual files or tree metadata, not a complete binary archive; Actions artifact listing returned zero artifacts. Do not treat downloaded source slices as a complete checkout. No extra potentially billable hosted-runner job initiated because available included quota could not be verified; existing credential workflow is unchanged.

Execute the following on a disposable, authorized Linux test host (not the MT5 trading host), with no actual credentials, no live account or broker terminal, and independently enforced outbound network denial during tests. First acquire repository and reviewed dependencies through normal authorized access, then disconnect/contain egress; simulation flags alone are insufficient. Do not use a privileged host with production credentials. Use Python 3.11+ and record actual dependency lock/version evidence; do not hide installation errors.

    git clone --no-checkout --no-recurse-submodules https://github.com/CodeCrazeCodeCrazeDev/tradingbot.git auth08-qualification
    cd auth08-qualification
    git fetch origin security/auth-08-r2-witness security/auth-08-r3-full-checkout
    git checkout --detach 3e61be697a8dec59400ce9fb6bc8c3daf5cee620
    git rev-parse HEAD
    git rev-parse HEAD^{tree}
    git status --porcelain
    git show origin/security/auth-08-r3-full-checkout:auth08_r3_inventory.py > ../auth08_r3_inventory.py
    python ../auth08_r3_inventory.py --ref HEAD --out ../capital-inventory.json
    python auth06_scan.py --ref HEAD

Require exact commit/tree above and no changes. Inventory output may include explicit gaps; retain exit status. Review gitlink/symlink separately. Install reviewed requirements_no_mt5.txt and requirements-dev.txt in a fresh environment; record installation failures and versions, never silently drop dependencies or change candidate. With network denied and synthetic-only setup, run the repository's configured full suite AND root tests (Linux shell):

    python -m pytest tests test_*.py --junitxml=../auth08-full.xml
    python -m pytest tests/architecture tests/foundation tests/security --junitxml=../auth08-boundaries.xml

Record exit statuses, collection errors, skips, environment, and per-test outcomes. Existing pytest.ini excludes historical archive/quarantine trees from discovery; retain those paths in static inventory and review separately. Existing CI references tests_new/ which is absent at the pinned tree; do not use that as a substitute for tests/. Root UID-specific labs need a separate disposable root-capable Linux environment with reviewed test source, never a production machine:

    python -W error::ResourceWarning -m unittest -v test_auth08_state test_auth08_r1_rollback test_auth08_r2_witness test_auth08_r2_paper

R2 reference paper fill was executed under source-slice conditions; complete-file execution and all-suite results still unverified. Prior standalone counts historical, not R3 passes. Do not upload raw logs, full history, credentials or unreviewed private source to public systems; preserve redacted evidence and full local originals under restricted access.

## Credential scan root blockers
R2 PR scan run 48500496805 job 148993361731 completed failure; logs 404 BlobNotFound again. Scanner code at blob 027cdea6fd88d54bf28aacc4bb18671a147f0c30 lines 14,38–54,86 necessarily treats OpenJarvis gitlink and both files larger than 16 MiB as incomplete on the pinned tree:
- docs/integration/module_inventory_20260307_155059.json (30,232,959 bytes)
- trading_bot/_archive/autonomous_logs/fix_report_20251209_230310.json (36,179,756 bytes)
Thus a complete scan on this tree cannot return clean with the current scanner even if no findings exist. This establishes deterministic coverage blockers, not the actual CI failure's complete root cause or secret finding count. Need inspect submodule pinned tree and oversized text, decode archives/binary formats as appropriate, LFS and history/all refs, rotate exposed provider credentials before real use. Do not waive these files or silence scanner. Operator must rotate actual MT5 trading/investor passwords and affected provider credentials; no credential values requested or accessed.

## Independent trust anchor / production boundary
Static inspection confirms R2 auth08_state.py lines 198–207 trust authority-supplied role; lines 223,236–237 trust primary authority's anchored boolean. Separate UIDs prevent primary DB owner from rewriting witness storage under tested assumptions, but a compromised authority can falsely assert anchoring and misrepresent roles. Both local stores can be rolled back together. No new same-host prototype qualifies G6.
Required external design: independently administered off-host witness or hardware-backed monotonic mechanism with an external epoch/reset anchor. Pin witness identity at clients; witness validates caller identity/capability and original signed intent, not a forwarded role string. Bind authenticated transition acknowledgments to session, epoch, sequence, request digest, previous and next state, fresh challenge and outcome; broker verifies direct witness response before authorizing new action. External witness must preserve durable monotonic state beyond host restore; absence, mismatches or unknown commits deny. Design a human-authorized reconciliation ceremony that preserves all consumed permits and halts across crash/restore; compare independent authenticated venue receipts and never retry ambiguous orders. Prove both-store rollback, false acknowledgment, wrong epoch, stale checkpoint, crash and transport cutoff in actual deployment. TPM key storage alone is not proof of rollback resistance; reset and enrollment lifecycle must be verified. No external provider or hardware provisioned, no performance qualification.
Native Windows qualification needs target evidence: non-admin distinct SIDs, read-only code and configuration, protected secrets and key custody, named-pipe peer token authentication, denied handle/process-memory access, controlled outbound networking, independent operator/venue cutoff. Do not run synthetic ACL probes against actual credentials. Windows runner success alone does not establish laptop/MT5 deployment isolation.

## Independent review handoff and final status
PR #568 has zero recorded reviews; no independent reviewer identified or granted access. This evidence packet is ready for review but not submitted to a named reviewer; independent signoff must evaluate exact frozen code, independently execute mandatory checks and reproduce failures. No self-approval, no merge.
G1 incomplete (tree enumeration only); G2 blocked (full checkout/test suite unavailable); G3 partial historical (R2 source-slice paper fill); G4 unqualified (Windows and transport); G5 failed/incomplete (CI and actual rotation); G6 partial/failed (same-host witness and recovery); G7 unqualified (no independent review).
Critical path is full checkout on an authorized disposable host or explicitly authorized included-quota CI runner, not another local architecture prototype. Obtain actual full-system evidence, contain every capital route and validate external trust boundary before proposing release. All seven frozen gates remain unqualified for production. No neural expansion or live execution.
