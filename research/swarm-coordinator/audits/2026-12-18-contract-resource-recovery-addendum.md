# Contract, authorization and resource recovery — 2026-12-18

## Recovery result

- The requested `ARC-0044` contract/source was not recovered from the current accessible repository trees, GitHub code-search response or Library semantic search.
- AEAN's latest stable handoff points to `ARC-0046`, not ARC-0044. The current AEAN worker handoff says ARC-0046's immutable contract/results remain unrecovered. GitHub code search returned no indexed ARC-0046 match; this does not prove the artifact does not exist elsewhere.
- Do not assume ARC-0044 and ARC-0046 are aliases or interchangeable.
- The AEAN `NEXT_ACTION.md` fetched from the research branch is dated 2026-12-13 and refers to an older checkpoint; it is stale relative to the 2026-12-18 `research/fnl_handoff/LATEST.json` pointer. The latest handoff is the operative current checkpoint.
- The Devin branch name `devin/research-swarm-jepa-controls` currently resolves to head `7777d80a638eb7f96baa5e883c679a8287d18dac` (2026-12-15). It is not the same as the 2026-12-18 AEAN observable-state worker branch `0e0812589318ddf48224e1ada76cc26a79ecc041`.

## FNL-001 recovered

The FNL-001 charter was recovered on the worker handoff branches at `research/fnl001/CHARTER.md`, blob `f0ab23e02978c8d0aa0cdc45df3c018d45ff7e8c`.

It sets:
- $0 additional spend; research branches only;
- no production changes, merges, payments or trading;
- one CPU thread and 1 GiB target peak memory;
- strong matched baselines, preregistration, negative results and evidence hashes;
- independent external reviewers remain required;
- AEAN neural training remains unauthorized absent positive preflight, data/license/ethics and reviewer/operator gates.

The charter's old line describing hourly :00/:15/:45 automation roles is stale. Current enabled schedules were re-read: AGFII System Audit daily ~08:00 EAT, AEAN Research Worker daily ~09:00 EAT, AGFII Research Worker daily ~10:00 EAT. Runs are flexible, not exact-time guarantees.

## AEAN preflight and research authorization

Current retrieved AEAN handoff `research/fnl_handoff/LATEST.json` (2026-12-18) records:
- status `OBSERVABLE_STATE_ADAPTER_GAP_CONFIRMED_SCHEMA_OWNER_INPUT_BLOCKED_NO_TRAINING`;
- no tests, training runs or datasets in the worker cycle;
- missing operator-frozen economic field schema and action catalog: stable IDs/order, types/units/ranges, provenance, observed_at/known_at, decision cutoff, missing/unknown/stale semantics and catalog version;
- training remains paused pending positive prospective preflight, operator/reviewer authorization, licensing, ethics, the 500-real-decisions / 20-ventures gate, FinNLI and independent adjudication.

The repository's `data/resource_preflight_2026-12-11.json` is historical, not a current machine measurement. It reports `research_execution_authorized=false`, four logical CPUs, 90% RAM used and 99.5% disk used at that snapshot. It also contains a local absolute Windows path; the exact path is deliberately not repeated here. No current access to the owner's laptop or filesystem was available.

The `IDENTIFIABILITY_PREFLIGHT_SPEC_V1.md` referenced in the older work order was not recovered from the expected branch-root path; a current authoritative preflight document and positive pass receipt remain outstanding.

## Data, ethics and reviewer status

- No lawful chronological financial dataset with a verified license and permitted research purpose was identified in the current retrieved handoffs.
- CAUSEE is described in historical handoff material as copyright-controlled with collaborative access contact; no unrestricted reuse or training license is evidenced.
- PSED/ICPSR ticket was historically awaiting substantive support response; no current approval evidence was retrieved.
- No written ethics determination, reviewer acceptance, independence/conflict disclosure or independent adjudication was verified.
- No private correspondence was copied into the repository; no outreach or dataset download was performed.

## Privacy finding — PUBLIC-REPO-001

Both repositories are currently public, including `aean-private`. The AEAN public tree contains a historical resource-preflight artifact with a local absolute Windows path and host resource metadata. This is not evidence of a credential leak, but it exposes unnecessary environment/user-path metadata. Do not change repository visibility, rewrite history or delete data under this audit. Owner should review whether the repo was intended to be public and authorize any visibility or sanitization decision separately.

## Next action

1. Obtain the canonical ARC-0044 source/path and confirm whether ARC-0046 is a separate contract; do not substitute.
2. Obtain the operator-frozen observable economic field/action schema and the current identifiability preflight specification/receipt.
3. Keep all neural training paused until the explicit license, ethics, 500/20, FinNLI, reviewer and operator gates are met.
4. Resolve AEAN CI startup evidence and qualify runner PRs before using them for research execution.
