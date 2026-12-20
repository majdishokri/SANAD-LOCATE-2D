# Full-panel pilot-domain development comparison

Status: exploratory (3 of 63 canonical Monte Carlo batches; 12 of 252 trajectories per cell).
Executed using actual pinned upstream source files, but local dependency versions differ from the required full-run environment. Not an official or confirmatory NVIDIA result.

Algorithm source frozen at commit f35ae277e9b5d56b2a09ce08cb4988e52de339a6 before scoring. The optional private frozen V2 is a four-row scan (no row oracle); only the adapter and hash are public.

Upstream source revision: 9aa9d0c72871f97840295ebaba28c8822897bf7e.
Local packages: {'sionna-bench': None, 'sionna': '2.2.1', 'torch': '2.9.1+cpu', 'numpy': '2.3.5', 'scipy': '1.17.0'}.
CPU: INTEL(R) XEON(R) PLATINUM 8573C.
All four methods received exactly the same observations. 96 reports/trajectory, 3 profiles, 4 terminal windows, full 11-point Eb/N0 grid. 9 distinct faulty indices among the 12 random trajectories; analytic unit tests cover all 16.
Repeated SNRs/windows/profiles within a trajectory are dependent; all averages below are descriptive. Only three independent batch clusters; no statistical superiority claim.

## Accuracy across the full Eb/N0 grid, 24 h window
Count correct / 12 for each profile and SNR. Comparators are elementary reference methods, not published OWLS.

| Profile | Eb/N0 dB | LOCATE 2D | V2 row scan | Power only | Dense planar LS |
|---|---:|---:|---:|---:|---:|
| joint | -10 | 12 | 8 | 10 | 12 |
| joint | -7.5 | 12 | 8 | 10 | 12 |
| joint | -5 | 12 | 8 | 10 | 12 |
| joint | -2.5 | 12 | 8 | 10 | 12 |
| joint | 0 | 12 | 7 | 10 | 12 |
| joint | 2.5 | 12 | 7 | 10 | 12 |
| joint | 5 | 12 | 8 | 10 | 12 |
| joint | 7.5 | 12 | 8 | 10 | 12 |
| joint | 10 | 12 | 8 | 10 | 12 |
| joint | 12.5 | 12 | 8 | 10 | 12 |
| joint | 15 | 12 | 8 | 10 | 12 |
| gain_only | -10 | 10 | 7 | 10 | 9 |
| gain_only | -7.5 | 10 | 7 | 10 | 8 |
| gain_only | -5 | 10 | 7 | 9 | 8 |
| gain_only | -2.5 | 10 | 7 | 10 | 8 |
| gain_only | 0 | 10 | 7 | 10 | 8 |
| gain_only | 2.5 | 10 | 7 | 10 | 8 |
| gain_only | 5 | 10 | 8 | 10 | 8 |
| gain_only | 7.5 | 10 | 8 | 10 | 8 |
| gain_only | 10 | 10 | 8 | 10 | 8 |
| gain_only | 12.5 | 10 | 8 | 10 | 8 |
| gain_only | 15 | 10 | 8 | 10 | 8 |
| phase_only | -10 | 12 | 5 | 0 | 10 |
| phase_only | -7.5 | 12 | 4 | 0 | 10 |
| phase_only | -5 | 12 | 5 | 0 | 10 |
| phase_only | -2.5 | 12 | 4 | 0 | 10 |
| phase_only | 0 | 12 | 4 | 0 | 9 |
| phase_only | 2.5 | 12 | 4 | 0 | 9 |
| phase_only | 5 | 12 | 4 | 0 | 9 |
| phase_only | 7.5 | 12 | 4 | 0 | 9 |
| phase_only | 10 | 12 | 4 | 0 | 9 |
| phase_only | 12.5 | 12 | 4 | 0 | 9 |
| phase_only | 15 | 12 | 4 | 0 | 9 |

## Descriptive mean localization accuracy (%) across all 11 Eb/N0 settings, by window & profile

| Profile | Reports | LOCATE 2D | V2 row scan | Power only | Dense planar LS |
|---|---:|---:|---:|---:|---:|
| joint | 12 | 100.00 | 59.85 | 81.06 | 76.52 |
| joint | 24 | 100.00 | 70.45 | 81.82 | 99.24 |
| joint | 48 | 100.00 | 65.91 | 84.85 | 98.48 |
| joint | 96 | 100.00 | 65.15 | 83.33 | 100.00 |
| gain_only | 12 | 80.30 | 54.55 | 81.06 | 63.64 |
| gain_only | 24 | 78.03 | 62.88 | 81.06 | 59.09 |
| gain_only | 48 | 84.09 | 62.12 | 84.85 | 62.88 |
| gain_only | 96 | 83.33 | 62.12 | 82.58 | 67.42 |
| phase_only | 12 | 77.27 | 21.97 | 0.00 | 37.12 |
| phase_only | 24 | 89.39 | 25.76 | 0.00 | 71.21 |
| phase_only | 48 | 100.00 | 31.06 | 0.00 | 77.27 |
| phase_only | 96 | 100.00 | 34.85 | 0.00 | 78.03 |

## Execution speed (CPU method-only, not channel generation)
Chronological windows are identical; one warm-up per batch, randomized method order per observation, one BLAS thread. Timing is descriptive wall-clock and includes method validation/wrapper overhead; not GPU or end-to-end benchmark speed. A separate direct accuracy cross-check ran briefly during this comparison.

| Reports | LOCATE 2D median ms | V2 row scan | Power only | Dense planar LS |
|---|---:|---:|---:|---:|
| 12 | 9.250 | 21.138 | 0.095 | 8.441 |
| 24 | 9.923 | 24.547 | 0.102 | 8.882 |
| 48 | 11.256 | 27.138 | 0.125 | 9.758 |
| 96 | 14.994 | 33.281 | 0.179 | 11.324 |

## Relative error/coverage at +15 dB, 96 reports

| Profile | Method | Median gain error (dB) | Median circular phase error (°) | Phase coverage |
|---|---|---:|---:|---:|
| joint | locate_2d | 0.104 | 0.624 | 100.0% |
| joint | v2_row_scan | 0.122 | 1.071 | 100.0% |
| joint | power_only | 0.104 | unavailable | 0.0% |
| joint | dense_planar_ls | 0.104 | 1.262 | 100.0% |
| gain_only | locate_2d | 0.104 | 0.337 | 100.0% |
| gain_only | v2_row_scan | 0.122 | 0.988 | 100.0% |
| gain_only | power_only | 0.104 | unavailable | 0.0% |
| gain_only | dense_planar_ls | 0.104 | 0.713 | 100.0% |
| phase_only | locate_2d | 0.063 | 0.624 | 100.0% |
| phase_only | v2_row_scan | 0.069 | 1.072 | 100.0% |
| phase_only | power_only | 0.063 | unavailable | 0.0% |
| phase_only | dense_planar_ls | 0.063 | 1.262 | 100.0% |

## Reproducibility metadata

Config fingerprint: a0486b98c733be1acb7b6ab22e9cc84b2e47de0df6f1730ebde92bdec6ca2ef4.
Input covariance SHA-256 by batch:
- Batch 0: 012d492522cbfaeb5a59bef81f34ee347abb1a1425b43d1ced812c11c1e7c56b
- Batch 1: 9feb90a38e020ad1a7de126ddd1638b9176cdc69b4d0b5001a58dba4afc3b781
- Batch 2: cdf683af81c07c87e90c472dc200504fe7ad2c61e0192dca5b6e2f73748875d9

Full canonical environment and all 63 batches remain pending. This study does not establish real hardware operation, unknown-panel detection, multi-fault diagnosis, or official benchmark acceptance.
