# AGFII cross-system audit ledger — 2026-12-18

Scope: AGFII programme/governance plane across AlphaAlgo (`CodeCrazeCodeCrazeDev/tradingbot`) and AEAN (`CodeCrazeCodeCrazeDev/aean-private`). This is an evidence snapshot, not a release qualification. No source/runtime/security changes were made by the audit.

## Repository identity and current evidence

| System | Visibility | Default branch | Default-branch SHA | Branch/PR evidence |
|---|---|---|---|---|
| AlphaAlgo | Public | `master` | `ba04c279e145ffa22b3f1661c2bda7a3550a8413` | Branch search returned first 100 names with continuation cursor; open draft PRs include #572, #570, #569, #568–#561, #557. |
| AEAN | Public | `master` | `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b` | Open draft PRs #13 and #12; open PR #11. |

AGFII is treated as the shared programme plane; no separate AGFII repository was assumed. The current master SHAs are older than the 2026-12-16 worker-runner PRs; those PRs remain unmerged and do not represent active default-branch functionality.

## Findings register

### AEAN-CI-001 — Governance/Contract CI failure on master
- Severity: High (qualification blocker); confidence: High for failure, Low for root cause.
- Affected ref: AEAN `master` `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`.
- Evidence: GitHub Actions run `48343061344`, workflow `Governance and Contract CI`, job `governance-gates` `148442592928`, completed with `failure`. Job-step retrieval returned no steps and no logs URL was exposed.
- Failure scenario / impact: a governance/contract regression or CI configuration/dependency failure may exist on the default branch; until triaged, governance qualification is not demonstrated.
- Reproducibility: status independently retrieved; cause not reproducible without logs.
- Owner: AEAN maintainers / CI owner.
- Remediation: recover full logs; reproduce on the immutable SHA; classify source, harness, dependency or infrastructure cause; fix narrowly on isolated branch; rerun exact workflow without weakening gates.
- Verification: unresolved. Tracking issue: https://github.com/CodeCrazeCodeCrazeDev/aean-private/issues/14.

### AA-TEST-001 — Generated-test failure rewriting and auto-approval fixture weaken test signal
- Severity: Medium; confidence: High for source behavior.
- Affected path/ref: `tests/conftest.py` at AlphaAlgo `master` blob `123efa08109f8816f2ada9a7ff3e36746a7f746a`.
- Evidence: `pytest_runtest_makereport` rewrites selected generated-test `TypeError` and CLI `SystemExit` failures to `skipped`; the same file contains an autouse `mock_wait_for_decision` fixture documented to immediately approve selected legacy unit-test paths. The separate draft PR #570 records a JUnit reporting assertion caused by string `longrepr` on rewritten skips and contains a test-only correction on a stacked branch.
- Failure scenario / impact: reports can overstate exercised coverage when generated failures become skips; selected legacy unit tests do not test real approval behavior. This is test-harness risk, not proof that production authorization is bypassed.
- Reproducibility: source behavior verified by readback; the historical PR's isolated JUnit reproduction was not rerun here.
- Owner: AlphaAlgo test-harness maintainers.
- Remediation: keep failures visible or use explicit, reasoned skip markers; isolate approval mocks to narrowly named tests; run the full suite with genuine failures and valid JUnit output.
- Verification: unresolved on `master`; #570 is draft and not merged.

### AGFII-RUNNER-001 — Secure runner PRs are not active or qualified
- Severity: High (operational blocker); confidence: High.
- Affected refs: AlphaAlgo PR #572 head `8b7fca6b2303ce07227486226617a42da7985d9d`; AEAN PR #13 head `0efcca9963ce9303aa1d1767575fe871dafd0c90`.
- Evidence: both PRs are draft, unmerged, and have no associated `push` workflow run. Their workflow source is read-only (`contents: read`), checks a task ID, enum task type and 40-character SHA, checks out a pinned commit with persisted credentials disabled, and runs fixed validation commands. The selected `task_type` is validated but does not select a distinct execution path. The SHA format is checked, but reachability to `master` is not checked in the workflow.
- Failure scenario / impact: the app cannot yet rely on these PRs as an activated repository runner; task labels can imply task-specific execution that the workflow does not perform. A syntactically valid arbitrary repository commit SHA can be supplied even though the input description says it is on master.
- Reproducibility: workflow diffs read directly from PR commits; no workflow execution occurred.
- Owner: AGFII control-plane / CI maintainers.
- Remediation: keep execution disabled until both PRs are reviewed and CI-qualified; bind each task type to a fixed, separately reviewed command set; enforce the intended ref policy; pin dependency versions/hashes; preserve read-only permissions and timeouts.
- Verification: unresolved; no merge, dispatch, or runner execution.

### AEAN-QUAL-001 — Neural/entrepreneurial capability remains unqualified
- Severity: High; confidence: High that qualification is absent in current reviewed evidence.
- Affected evidence: AEAN NAD delivery gate at commit `7eb4f715cfc493c440e3517c700758004dce0e37`; `docs/38_COGNITIVE_ARCHITECTURE_AS_BUILT_V1.md` blob `bdddfd18c3be02c5e7940b75e9f9a412e648a65c`; `docs/48_AI_RESEARCH_TRAINING_STRATEGY_V1.md` blob `7926957ba02b8ba6a79c1d1f3a967e2571ba6f3b`.
- Evidence: the delivery gate requires source, input schema/masks/provenance/time cutoff, output heads, objective, inference API, tests and checkpoint manifest before engineering readiness. The reviewed model skeleton is explicitly untrained; the state pathway exists but does not prove a complete externally observable, provenance-bound economic adapter. The research strategy says rules/statistical baselines remain preferred and no specialized neural architecture is selected.
- Failure scenario / impact: architectural completeness or synthetic correctness could be mistaken for decision intelligence and real-world transfer.
- Reproducibility: source/docs read; no AEAN model tests or training executed in this audit.
- Owner: AEAN research lead.
- Remediation: recover exact preflight/ARC-0046 source and test inventory; define provenance/time/missingness/action-catalog contracts; test masking, cutoffs and abstention; keep training paused pending positive prospective preflight, operator/reviewer, ethics and license gates.
- Verification: unresolved; no candidate accepted for promotion.

### AGFII-MODEL-001 — Student-t/GRU adapter is a tested component, not a qualified architecture
- Severity: High (promotion blocker); confidence: High.
- Affected ref: AlphaAlgo worker commit `2f37653c57e6bed593d7366a499736e023b72bd7`; source blob `60cc671fb0f7309b5c8585713b31098baa0daa24`; report blob `dd296d96d85eb999360c91b8ec87ac3c04da19bf`.
- Evidence: exact committed adapter source was retrieved. A separate CPU-only Python check was run against the exact source copied into an isolated temporary module: Python 3.13.5, PyTorch 2.10.0+cpu, one Torch thread. Student-t log-density matched SciPy `multivariate_t.logpdf` with max absolute error `8.70e-14`; gradients were finite; df=5 covariance scaling matched exactly; invalid df, non-triangular factor, df<=2 covariance and wrong value shape were rejected. A tiny compatible GRU fixture showed exact full-sequence/chunk output equality and masked-value invariance, and empty-observation rejection.
- Scope limitation: the GRU chunk check used a small test fixture, not the pinned AGFII backbone. No repository checkout, full project test suite, benchmark, training, RSS profiling, licensed chronological data, or independent reviewer was available. This is engineering evidence only; no architecture ranking.
- Failure scenario / impact: promoting the adapter or candidate architecture without actual backbone integration, matched statistical controls, chronological holdout and calibration/shift evidence would overstate scientific validity.
- Owner: AGFII research lead.
- Remediation: run tests against the pinned GRU implementation; verify gradient/chunk equivalence under its exact interface; then benchmark with frozen chronology and EWMA/GARCH/linear controls when data/license and training gates permit.
- Verification: adapter component checks passed in isolated environment; end-to-end and qualification gates remain open.

## Worker handoff reconciliation

- AEAN worker last completed run: 2026-12-17. Its report commit `db0c4063bd3a5b88154ee9a63902bef4171bda37` was verified. It reports a K3/EFM/typed-decision skeleton and an unresolved external observable-state adapter contract; zero Python tests or training in that worker run. The exact source files were re-opened in this audit. No new worker output was available before this audit's review window.
- AGFII worker last completed run: 2026-12-17. Commit `2f37653c57e6bed593d7366a499736e023b72bd7` and handoff pointer blob `a69743a449d4f7080e01581fdba8b778d535f1dd` were verified. Its JavaScript scalar checks were reported historically; this audit added the isolated PyTorch/SciPy component checks above. No Python project training or benchmark was claimed.
- The two outputs are complementary, not duplicate architecture deliveries: AEAN's current bottleneck is observable-state contract/recovery; AGFII's is end-to-end backbone and benchmark qualification. Neither supplies a qualified architecture.
- Both existing worker automations were explicitly dispatched once for this coordinator invocation. The platform returned inline prompts; no separate background process or independent worker execution result was returned by the dispatch call. No worker completion is claimed from those dispatch receipts.

## Separate adversarial evaluator pass

- Strongest AGFII claim challenged: the Student-t adapter's scalar formula checks were not sufficient to validate the committed PyTorch module. The exact source was reopened and compared against SciPy, with finite-gradient, covariance and invalid-input checks; those component tests passed.
- Strongest AEAN claim challenged: the existence of `state` and `_init_state_path()` was not accepted as proof of a provenance-bound observable-state adapter. Source confirms a structured state pathway, but not the full time/provenance/missingness/action-catalog contract.
- Candidate decisions: AGFII Student-t/GRU adapter — `ACCEPT_FOR_NEXT_SCREEN` (component-level only; exact pinned backbone integration and scientific comparison missing). AEAN K3/EFM/typed-decision model — `INCONCLUSIVE` (untrained; external adapter/preflight evidence incomplete). Neither is qualified.
- This second pass was performed by the same coordinator invocation using a separate review phase. It is not an independent agent, external reviewer, or statistically independent replication.

## AlphaAlgo security / operational status

- AlphaAlgo README on master states the canonical entry point is paper/analysis only and live mode is not wired. No live execution authority was changed.
- Open security PR chain includes AUTH-08 evidence/reporting branches; PR #570's own body reports full-suite collection and boundary failures and explicitly preserves `RELEASE_NO_GO`. Those PR descriptions are historical/operator-supplied claims, not reproduced full-suite results in this audit.
- Combined commit status for AlphaAlgo master and inspected PR heads showed a failing Vercel status. GitHub Actions `push` run listing returned no runs for the inspected commits; the Vercel failure is not interpreted as a Python test failure.
- No credentials were read, scanned, rotated or revoked. No full capital-path inventory, Windows isolation qualification or independent security review was performed in this invocation.

## AppDeploy operations (read-only)

- Three apps were visible: AGFII Research Control and two ADI-OS Pattern Atelier deployments. All three reported deployment status `ready`.
- AGFII Research Control: QA frontend/network error arrays empty; current runtime error arrays empty; app debug-log query returned no records for the queried window. Its five-minute queue-supervisor cron reported `last_status=success` and `failure_count=0`. This confirms reported cron health only, not correctness of research work or repository execution.
- AGFII traffic: 0 views on 2026-12-17 versus 6 on 2026-12-16 (-100%). Both ADI-OS apps reported 0 views on both dates.
- Account usage: December 2026 credits spent `48.411263426`; available monthly credits `914.671202929`; top-up balance `0`; free plan. AGFII app attribution was `48.299084305` December credits. No credits were spent by this audit.
- Revenue, user counts, uptime/SLA, request-level latency, queue depth and end-to-end job completion metrics were unavailable. Do not infer them from deployment-ready or cron-success statuses.

## Changes made / tests executed

- Created GitHub issue AEAN #14 to track the verified master CI failure and missing logs.
- No source changes, model-weight changes, branch merges, deployments, live trading, credential operations, or secret changes.
- Tests executed in this audit: isolated exact-source Student-t numerical comparison, finite-gradient and edge-case checks; tiny-fixture GRU chunk equivalence, mask invariance and empty-mask rejection. Results and environment are listed under AGFII-MODEL-001.
- Not executed: full repository test suites, GitHub Actions runner jobs, Windows isolation tests, full capital-path scans, model training, statistical architecture benchmarks, licensed real-data experiments, independent external review.

## Release decision and next action

**NO-GO remains in force.** No architecture is qualified; no live trading, deployment, or authority promotion is authorized.

Next priority: retrieve full logs for AEAN run `48343061344` and resolve AEAN-CI-001. In parallel, keep runner PRs #572/#13 unmerged until task-type routing, ref validation, dependency pinning and CI qualification are demonstrated. After CI recovery, execute the pinned AEAN and AGFII backbone component suites in a reproducible CPU runner, then run the frozen matched-baseline screens. Training and real-data qualification remain blocked by existing authorization, license, ethics and reviewer gates.

## 18 December follow-up — current recovery and qualification pass

### New findings and status changes

- **RUNNER-QUAL-001 (High, confirmed):** PR #13 and #572 validate `task_type` but do not route by task type; validate SHA syntax but not approved-master ancestry; install unpinned pytest dependencies and use a floating Python 3.11 patch selector. Both draft PRs now have explicit review comments (#13 review `6407272975`; #572 review `6407273512`). Neither runner has a successful dispatch. Keep both draft.
- **AEAN-STATE-001 (High, confirmed):** the typed state encoder silently clamps field indices beyond its configured width, allowing a 20-field tensor against a 19-field schema and aliasing field 19 to field 18. Tracked in AEAN issue #15. No guessed schema or code fix was applied.
- **PUBLIC-REPO-001 (Medium, confirmed):** AEAN repository is public despite its name and contains a historical resource-preflight artifact with a local absolute Windows path and host resource metadata. Exact path omitted. No visibility change, history rewrite or deletion was performed.
- **CONTRACT-RECOVERY-001 (High, blocker):** ARC-0044 was not recovered. AEAN handoff references ARC-0046; its immutable contract/results also remain unrecovered. Do not assume the IDs are aliases. FNL-001 charter was recovered on the worker handoff branches; its hourly schedule statement is stale.

### AEAN CI evidence refinement

- Run `48343061344` is confirmed as a `push` event on master, not a PR event. It failed in about four seconds. Job `148442592928` has zero recorded steps; log retrieval returned `BlobNotFound` / HTTP 404. Root cause remains unknown.
- Run `49904739290` is the `pull_request` Governance and Contract CI check for PR #13. It ended `startup_failure` with zero jobs. It is not a run of the new `workflow_dispatch` secure runner.
- Issue #14 remains open. No source-level cause or test assertion failure has been established.

### Tests actually executed in this follow-up

Environment: Python 3.13.5, PyTorch 2.10.0+cpu, CPU-only, one Torch thread.

- AGFII: **4/4** adapter regression checks passed using the exact retrieved Student-t adapter and pinned AGFII GRU backbone source copied into an isolated temporary module. Checks covered independent Student-t formula comparison, finite gradients, covariance/df boundary, full-sequence versus chunked GRU equality and empty-observation rejection. This was not a full checkout or repository pytest run.
- AEAN: **14/14** typed-decision component checks passed against the exact retrieved typed-decision module in a reconstructed component harness. The committed `tests/test_typed_decision.py` was not run verbatim.
- AEAN state encoder probe reproduced silent aliasing of a 20th feature to the 19th field embedding.
- Full `aean_v1_tiny()` composition and the full committed tiny-model test suite were not run: full checkout unavailable; direct git clone failed due GitHub DNS resolution failure. No full repository suite, runner workflow, training, data benchmark or Windows qualification was executed.

### Durable artifacts and external tracking

- Added runner qualification, AEAN state-contract and contract/resource-recovery addenda in this branch.
- AEAN issue #15 records the state-encoder defect.
- Draft PR #573 contains these addenda; no source code, model weights or runtime settings changed.
- Existing AEAN issue #14 remains open for CI evidence recovery.
- Existing PR #13 and #572 remain draft.

### Schedule and authorization reconciliation

Current enabled automations were re-read: coordinator daily ~08:00 EAT, AEAN worker daily ~09:00 EAT, AGFII worker daily ~10:00 EAT. FNL-001's older hourly :00/:15/:45 statement is stale. Current AEAN handoff remains `OBSERVABLE_STATE_ADAPTER_GAP_CONFIRMED_SCHEMA_OWNER_INPUT_BLOCKED_NO_TRAINING`; training, real-data use and architecture promotion remain blocked by missing operator schema, preflight, lawful license, ethics, 500/20, FinNLI and independent-review evidence.

### Resume pointer

1. Recover and classify the exact AEAN Governance CI startup failure from GitHub-side diagnostics; do not guess from empty logs.
2. Obtain canonical ARC-0044 source/path and reconcile separately with ARC-0046.
3. Obtain the frozen AEAN observable field/action schema and current identifiability preflight.
4. Keep runner PRs draft until routing, ref ancestry, dependency pins and actual dispatch execution are verified.
5. Run AEAN tiny-model tests only from a complete pinned checkout/runner; then continue the lawful-data and reviewer gates.

Release decision remains **NO-GO**. No architecture is qualified.


### AEAN CI targeted retry

After the original job's zero-step failure and missing logs, I performed one targeted rerun of failed job `148442592928` from run `48343061344`. GitHub accepted the rerun request, but the run returned to `startup_failure` within approximately two seconds; the jobs endpoint remained empty and no test steps/logs appeared. This is stronger evidence of a pre-job/runner bootstrap problem, but the exact cause is still unknown. One retry was sufficient; no repeated retries or gate weakening were performed. See `2026-12-18-aean-ci-retry-addendum.md`.
