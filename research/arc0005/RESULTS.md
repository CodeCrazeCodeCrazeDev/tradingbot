# ARC-0005 — baseline integrity and synthetic neural screen
Base 82e260675f96300e4f7356520875f626af8adbab. Patch fc1e9d34ac775133f44b34d4f9c8be16fc563a15 changes the binary prior to counts.get(1, 0.0), not majority frequency. Fetched branch confirms change; master rechecked unchanged. Five extracted-logic cases (80/20, 20/80, all zero, all one, balanced) passed locally; full repository module and suite NOT executed. 
Run: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python probe.py > result.json. Environment numpy 2.3.5, sklearn 1.8.0, torch 2.10.0+cpu, Linux CPU. Synthetic independent sequence windows, train 1800/seed, 600 held-out per regime per seed; seeds 11/23/37. GRU 553 parameters, 20 epochs, 2.5675s wall, peak RSS 440524 KiB. No market data, no live trading or spend.
Brier (old prior, fixed prior, logistic, GRU):
11 ID: .30267809,.23498179,.16755515,.17401557
11 shift: .30039105,.23726883,.29967447,.29968435
23 ID: .31297902,.23472716,.14688754,.15389353
23 shift: .32121606,.22649012,.26189057,.25911438
37 ID: .31673332,.22246667,.14614084,.14775258
37 shift: .31626666,.22293333,.27489252,.27281594
Paired episode bootstrap 95% gain interval (best observed non-neural minus GRU Brier): ID [-.00863964,-.00154968]; shift [-.06109698,-.03560248]. Descriptive only: comparator chosen on test for conservative retrospective screen; ignores between-training-seed uncertainty. Predefined gate false. Synthetic target is logistic by construction; no claim about markets or general architecture superiority. No promotion. Local source SHA256 07f85925d382b2d2c93b8c74c05b95f592f794f9d0c8a8982b5eec335fdad612; local result SHA256 fcfbe9e6310318acd983db4f8f0f1d0fb4d4bf226dd493aa5e20d51caff297b9. Full clone DNS blocked. Next: verify actual module regression tests on authorized checkout, add chronological independently licensed data and dev-selected baseline, then investigate distribution-shift detection/abstention. Preserve execution and data-entitlement gates. No independent qualification.
