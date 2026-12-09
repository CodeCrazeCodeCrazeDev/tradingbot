# AUTH-08 qualification decision — RELEASE_NO_GO

Frozen candidate: 3dcd326f1d5a935931a3f2cc13d00d5936bbd505 (AUTH-07 stack).
Acceptance contract frozen first at d55135e0b34567aeba7e7b09a6d37afb24624241.
Decision: REJECTED_FOR_RELEASE. This is a self-performed adversarial audit, not an independent reviewer sign-off. No production changes, live orders, provider login or additional paid work.

## Reproduced evidence
Local exact Git blobs: auth01_boundary.py 4e0f56442847d033ded6e9f638b2a37367510ff5; auth02_execution_gate.py abbb4ad8ad2a665563da11f75a1b599137a7242c; auth05_identity.py 53d4aee6628fb380cb2602eb3c78636a4ef315cc; auth06_scan.py 027cdea6fd88d54bf28aacc4bb18671a147f0c30; auth06_vault.py de045505753e2b17136350127b1bd56981cd505d; auth07_recovery.py d4792a5ee5cf508082982a2afc4a1ca0f8190ff4. All test file blobs match the previously recorded pinned values.
- Unprivileged standalone regression: 66 discovered, 65 passed, 1 skipped (root-only), 0 failed, 2.004 seconds. Root-only operator file test separately passed in 1.813 seconds. Benign Git configuration permission warnings. This is not the full repository suite.
- AUTH-03/04 lab source hashes matched (6a7525dacae73f9d32fbba5b0753149d85f935c1 and ab984741c61a0b5881049df046cf0a42209d4fc0). AUTH-03 rerun exceeded 25-second tool deadline; no fresh pass assigned. AUTH-04 not rerun.
- New exact-source probe auth08_probe.py (ec0dc97e970de88b701ad8a71620f9627dcec8eb) ran with synthetic keys and temporary files only. Exit 1, 6 checks pass, 3 fail. Re-run: python auth08_probe.py
  - old_ready_state_rollback: FAIL_ACCEPTED
  - consumed_ledger_rollback: FAIL_ACCEPTED
  - registry_revocation_and_replay_rollback: FAIL_ACCEPTED
  - normal halt, ordinary replay rejection, normal revocation, missing receipt recovery denial, research key rejection and dual-permit/operator lease: PASS.
  The probe restores previously valid files with storage-owner privileges. It does NOT establish unauthorized filesystem access by a research UID. The positive path consumes a permit, not an actual paper fill. Independent anti-rollback state is absent.
- GitHub Actions credential snapshot gate on frozen AUTH-07 PR: run 48419343166, job 148716024061, completed failure. Job log download returned 404 BlobNotFound; cause and finding counts unknown. No clean scan claim.

## Targeted capital-path and migration inventory
Connector keyword searches (order_send, place_order, submit_order, propose_action, TRADE_EXECUTION, MT5_PASSWORD) are limited and refer to indexed repository content, not exhaustive pinned-tree traversal. Pinned source confirmed:
- trading_bot/core/csc/controller.py:746,825 calls disabled unsigned propose_action. Stage 12 can only use the obsolete consensus/dispatch path.
- trading_bot/unified_bot.py:213-218 constructs paper service without authorization or emergency gate and attaches legacy bridge.
- trading_bot/core/execution_bridge.py: execute builds typed order then invokes unsigned service.submit; no independently signed intent. No signed observation can automatically be converted into execution authority.
- trading_bot/brokers/mt5_adapter.py constructor warns of quarantine but proceeds to initialize/connect; warning is not containment.
- trading_bot/safety/emergency_kill_switch.py:246 direct broker order call; reset and delete-file restart guidance remain. No independent transport cutoff.
- trading_bot/execution/trade_executor.py constructor warns about parallel execution, not a hard deny. Other indexed candidate direct paths: connectors/mt5_connector.py, brokers/broker_adapter.py, brokers/real_broker_integration.py, monitoring/live_monitor.py, safety/connectivity_monitor.py, connectors/exchange_abstraction.py, critical_fixes/multi_layer_kill_switch.py, scripts/launchers/mvp_bot.py and mvp_bot_fixed.py. Reachability/behavior of all hits not established. Need enumerate actual pinned tree, aliases, dynamic imports, processes, network and external broker controls.
No migration of CSC execution in this audit: manufacturing approval from its same-process consensus or adding an unsigned compatibility fallback would violate G2/G3. No full private repository checkout: git ls-remote failed DNS in sandbox. Connector fetch supports individual known files, not complete checkout. Full suite and existing integration tests not executed.

## Mandatory gates
G1 FAIL/INCOMPLETE — direct capital paths and incomplete exhaustive inventory.
G2 FAIL — verified static wiring incompatibility, full suite unavailable.
G3 PARTIAL — synthetic permit + halt + reconciliation passed, no canonical end-to-end fill.
G4 NOT QUALIFIED — root-only UID file test passed; native Windows IPC, key custody, transport cutoff and full cross-process adversarial qualification absent.
G5 FAIL/INCOMPLETE — CI failed, logs unavailable, history scan and provider rotation unverified.
G6 FAIL — three rollback reproductions. No external monotonic checkpoint or complete recovery.
G7 NOT QUALIFIED — no independent reviewer or complete evidence manifest.

## Critical path
1. Freeze current candidate and preserve failing probe. Do not merge.
2. Establish independently protected monotonic security-state authority, with atomic sequencing of acceptance, consumption, revocation and halt; missing or stale state must deny. Specify attacker model, crash protocol and external checkpoint custody. A second file beside the database is not sufficient. Re-run probe without changing acceptance criteria.
3. Acquire full pinned checkout and enumerate every actual capital route, close direct broker paths with external enforcement, reconcile real Windows role/transport/credential boundaries.
4. Migrate CSC to proposal-only ingress and separately provision typed paper intent pipeline with genuine independent risk and shield approvals plus operator lease. Preserve independent emergency path. Full suite, no hidden compatibility bypass.
5. Resolve CI failure, rotate exposed credentials at provider, scan history, verify recovery and native Windows isolation. Obtain independent reviewer for exact final candidate.

Do not resume neural architecture expansion or live execution. No claim that passing prior isolated tests proves system security.
