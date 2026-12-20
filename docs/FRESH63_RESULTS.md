# Confirmatory fresh-seed results — 63/63 batches

**Completed 20 December 2026; author-provided evidence audited. Proposed new diagnostic task, not an official NVIDIA benchmark result.**

Frozen LOCATE 2D v0.1.0 was evaluated without fitting or test tuning on the pinned Sionna Bench UMi channel and pilot configuration. This confirmatory experiment compares LOCATE against two transparent references, dense planar LS and power-only localization. The separate full comparison against four literature-derived calibration baselines is in progress; its earlier [three-batch results](PUBLISHED_DEVELOPMENT_RESULTS.md) remain exploratory and are not pooled with the confirmatory data.

## Verified primary endpoint

Conditional top-1 localization of one drifting element among all 16 candidates, joint gain/phase drift, terminal 96-report window, equal mean across all 11 Eb/N0 points. There are 252 distinct trajectory slots per cell and 63 independent Monte Carlo batch clusters. The 2,772 repeated SNR evaluations per method are paired, not independent additional trajectories.

| Method | Correct / 2,772 SNR-condition cases | Accuracy | 95% batch-bootstrap CI | Paired delta vs dense LS | 95% paired CI (pp) |
|---|---:|---:|---:|---:|---:|
| SANAD LOCATE 2D | 2,736 | 98.70% | [97.37%, 99.75%] | +2.74 pp | [+1.15, +4.55] |
| Power only | 2,526 | 91.13% | [87.95%, 94.23%] | -4.83 pp | [-8.04, -1.59] |
| Dense planar LS | 2,660 | 95.96% | [93.61%, 97.94%] | +0.00 pp | [+0.00, +0.00] |

The paired improvement over dense planar LS is **+2.74 percentage points**, with a 95% empirical batch-cluster bootstrap interval of **+1.15 to +4.55 pp** (1,000 resamples, seed 73). This supports the predeclared comparison within this specific simulation protocol. It is not evidence of universal superiority or a comparison against all published calibration methods.

## All profiles and observation windows

Mean conditional top-1 accuracy over all 11 Eb/N0 values (descriptive secondary results). Nominal report spacing is 15 minutes; channel drops are not continuous real-world telemetry.

| Method | Profile | 3 h (12) | 6 h (24) | 12 h (48) | 24 h (96) |
|---|---|---:|---:|---:|---:|
| SANAD LOCATE 2D | joint | 91.16% | 97.51% | 98.67% | 98.70% |
| SANAD LOCATE 2D | gain_only | 71.93% | 84.78% | 90.58% | 91.05% |
| SANAD LOCATE 2D | phase_only | 74.96% | 88.46% | 93.18% | 93.87% |
| Power only | joint | 73.48% | 85.57% | 90.73% | 91.13% |
| Power only | gain_only | 73.52% | 85.53% | 90.73% | 91.13% |
| Power only | phase_only | 4.80% | 6.93% | 6.35% | 6.28% |
| Dense planar LS | joint | 81.57% | 93.00% | 95.71% | 95.96% |
| Dense planar LS | gain_only | 62.30% | 78.17% | 85.46% | 86.29% |
| Dense planar LS | phase_only | 63.10% | 79.69% | 85.06% | 86.90% |

LOCATE leads both references on joint and phase-only drift in the 24-hour window. Power-only localization is slightly better for gain-only drift (91.13% versus 91.05%) and incapable of useful phase estimation. LOCATE has no uniform speed or accuracy dominance.

## Complete terminal-window SNR grid

Number correctly localized out of 252 in each cell; each trajectory is reused across Eb/N0 and profiles. All four windows and all 132 profile/window/SNR cells are provided in [machine-readable aggregate counts](FRESH63_CELL_COUNTS.csv).

| Profile | Eb/N0 (dB) | LOCATE 2D | Power only | Dense planar LS |
|---|---:|---:|---:|---:|
| joint | -10 | 250 | 240 | 244 |
| joint | -7.5 | 249 | 235 | 245 |
| joint | -5 | 250 | 232 | 242 |
| joint | -2.5 | 250 | 231 | 242 |
| joint | 0 | 249 | 230 | 241 |
| joint | 2.5 | 248 | 228 | 241 |
| joint | 5 | 248 | 226 | 241 |
| joint | 7.5 | 248 | 226 | 241 |
| joint | 10 | 248 | 226 | 241 |
| joint | 12.5 | 248 | 226 | 241 |
| joint | 15 | 248 | 226 | 241 |
| gain_only | -10 | 242 | 240 | 222 |
| gain_only | -7.5 | 235 | 235 | 218 |
| gain_only | -5 | 232 | 232 | 221 |
| gain_only | -2.5 | 230 | 231 | 219 |
| gain_only | 0 | 229 | 230 | 219 |
| gain_only | 2.5 | 228 | 228 | 217 |
| gain_only | 5 | 227 | 226 | 216 |
| gain_only | 7.5 | 226 | 226 | 215 |
| gain_only | 10 | 225 | 226 | 215 |
| gain_only | 12.5 | 225 | 226 | 215 |
| gain_only | 15 | 225 | 226 | 215 |
| phase_only | -10 | 242 | 14 | 222 |
| phase_only | -7.5 | 242 | 15 | 222 |
| phase_only | -5 | 242 | 17 | 221 |
| phase_only | -2.5 | 240 | 15 | 218 |
| phase_only | 0 | 239 | 17 | 218 |
| phase_only | 2.5 | 236 | 17 | 217 |
| phase_only | 5 | 233 | 16 | 216 |
| phase_only | 7.5 | 232 | 15 | 217 |
| phase_only | 10 | 232 | 16 | 219 |
| phase_only | 12.5 | 232 | 16 | 220 |
| phase_only | 15 | 232 | 16 | 219 |

## Relative calibration error at +15 dB, 96 reports

Median absolute gain error and median circular phase error at the true fault index, regardless of localization success.

| Method | Profile | Gain error (dB) | Phase error (°) | Prediction coverage | Phase coverage |
|---|---|---:|---:|---:|---:|
| SANAD LOCATE 2D | joint | 0.106 | 0.692 | 100.0% | 100.0% |
| SANAD LOCATE 2D | gain_only | 0.106 | 0.520 | 100.0% | 100.0% |
| SANAD LOCATE 2D | phase_only | 0.081 | 0.691 | 100.0% | 100.0% |
| Power only | joint | 0.106 | unavailable | 100.0% | 0.0% |
| Power only | gain_only | 0.106 | unavailable | 100.0% | 0.0% |
| Power only | phase_only | 0.081 | unavailable | 100.0% | 0.0% |
| Dense planar LS | joint | 0.106 | 1.118 | 100.0% | 100.0% |
| Dense planar LS | gain_only | 0.106 | 0.931 | 100.0% | 100.0% |
| Dense planar LS | phase_only | 0.081 | 1.118 | 100.0% | 100.0% |

## Method-only CPU latency

Single recorded hardware group: Intel Xeon CPU @ 2.00 GHz; Tesla T4 used for channel generation, not estimator timing. Wall-clock median / p95 in ms; all fault profiles and SNRs, warmed methods and randomized order, one BLAS thread. Each row is for one observation window; do **not** compare these timings directly with the four-window method latency in the separate published-comparator experiment.

| Method | 3 h median / p95 | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|
| SANAD LOCATE 2D | 2.514 / 4.392 | 2.728 / 4.733 | 3.188 / 5.457 | 3.925 / 6.595 |
| Power only | 0.112 / 0.184 | 0.123 / 0.203 | 0.152 / 0.248 | 0.210 / 0.332 |
| Dense planar LS | 2.410 / 4.210 | 2.539 / 4.490 | 2.751 / 4.826 | 3.200 / 5.537 |

LOCATE takes 3.925 ms median for the 96-report window, versus 3.200 ms for dense LS and 0.210 ms for the simple power-only method. Its gain in localization accuracy entails a modest latency cost versus those references; speed claims against published alternatives require the full separate run.

## Validation and provenance

- Complete: 63 batches × 4 trajectories; 252 trajectories per fault/profile/window/SNR. 133,056 method-trial rows including matched healthy controls; all 396 fault metric cells present.
- All 16 planted antenna indices covered (counts sum to 252): 0: 19, 1: 18, 2: 15, 3: 11, 4: 16, 5: 13, 6: 14, 7: 13, 8: 15, 9: 22, 10: 22, 11: 11, 12: 20, 13: 15, 14: 14, 15: 14.
- Fresh seed range 20,261,220–20,267,267; 6,048 distinct channel-batch/report seeds with no overlap with the original development seed domain. Observed missing fraction 5.02%.
- Strict environment passed: Python 3.12.16; Sionna 2.1.0; Sionna Bench 0.1.0; PyTorch 2.11.0+cu126; NumPy 2.4.4; SciPy 1.17.1. NVIDIA Tesla T4 channel simulation.
- Independently audited uploaded ZIP: CRC, all 15 recorded file SHA-256 hashes, config/run/seed fingerprints, frozen estimator hash, seed/label/missing-mask regeneration, unique paired trial keys, metrics and confidence intervals recomputed from trial rows, confusion/per-element counts, primary endpoint. Raw covariances were **not** included in the ZIP and therefore were not independently regenerated in this audit.
- Reproduction metadata: [FRESH63_PROVENANCE.json](FRESH63_PROVENANCE.json). The original full evidence archive remains retained by the author. Public files contain aggregate counts, hashes, and methodology, not the entire raw trial archive.

## Scientific scope

The test establishes conditional single-element relative localization on a 4×4 synthetic UMi panel with a known suspect-panel assumption. Healthy controls support descriptive score characterization, not detection/false-alarm claims. No hardware, multi-fault, absolute calibration, beamforming recovery, NMSE/BER/BLER, general SOTA or official NVIDIA acceptance claim is made. The full literature comparison is in progress.
