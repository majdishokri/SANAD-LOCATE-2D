# Published-calibration comparison — exploratory development run

**Not a full or official NVIDIA result.** 3/63 original cached Sionna batches (12 trajectories per cell), 9 of 16 distinct planted antenna indices. Full 11-point SNR sweep, all 4 windows and 3 fault profiles + matched healthy controls. Every method received exactly the same 16×16 pilot-derived covariance sequence. All four literature-derived implementations passed 4 unit tests, including every ideal antenna/profile, permutations, missing input and independent Wishart-metric equivalence. Frozen LOCATE and dense LS predictions were verified byte-for-byte as CSV predicted/true-correct fields on all 4,224 prior records. Models and adaptation limits: [PUBLISHED_COMPARATORS.md](PUBLISHED_COMPARATORS.md).

The actual observations are those of the earlier development run (Sionna 2.2.1, Torch 2.9.1 CPU, NumPy 2.3.5, SciPy 1.17.0, upstream source revision 9aa9d0c); these are **not** the required full-run dependency versions. No tuning or method selection using correctness. Only 3 independent batch clusters; no inference of statistical superiority. Multiple SNRs/profiles/windows reuse trajectories.

## 24-hour results

| Method | Joint accuracy | Gain-only accuracy | Phase-only accuracy | Median all 4 windows (ms) | p95 (ms) |
|---|---:|---:|---:|---:|---:|
| SANAD LOCATE 2D | 100.00% | 83.33% | 100.00% | 24.228 | 75.109 |
| Dense planar LS | 100.00% | 67.42% | 78.03% | 20.001 | 64.585 |
| Liu logcal-URA | 94.70% | 66.67% | 90.15% | 22.203 | 66.040 |
| Liu lincal-URA | 100.00% | 68.18% | 83.33% | 38.744 | 106.100 |
| Dillon omnical-URA | 100.00% | 68.18% | 83.33% | 128.144 | 370.956 |
| Weiss–Yeredor OWLS-URA | 100.00% | 90.91% | 90.91% | 219.914 | 536.134 |

LOCATE ties multiple calibrators for combined drift, has the highest phase-only accuracy on this small sample, but trails full-covariance OWLS on gain-only drift. Its method-only four-window median is about 9.08× shorter than OWLS; logcal and the simple dense reference are slightly faster than LOCATE. Timings are exploratory wall-clock CPU measurements using 3 concurrently running single-BLAS-thread workers on the same host; not uncontended or GPU timing. Do not compare against the earlier single-window timing.

## All windows, average accuracy over 11 Eb/N0 points

| Method | Profile | 3 h | 6 h | 12 h | 24 h |
|---|---|---:|---:|---:|---:|
| SANAD LOCATE 2D | joint | 100.00% | 100.00% | 100.00% | 100.00% |
| SANAD LOCATE 2D | gain_only | 80.30% | 78.03% | 84.09% | 83.33% |
| SANAD LOCATE 2D | phase_only | 77.27% | 89.39% | 100.00% | 100.00% |
| Dense planar LS | joint | 76.52% | 99.24% | 98.48% | 100.00% |
| Dense planar LS | gain_only | 63.64% | 59.09% | 62.88% | 67.42% |
| Dense planar LS | phase_only | 37.12% | 71.21% | 77.27% | 78.03% |
| Liu logcal-URA | joint | 79.55% | 94.70% | 93.94% | 94.70% |
| Liu logcal-URA | gain_only | 66.67% | 66.67% | 66.67% | 66.67% |
| Liu logcal-URA | phase_only | 48.48% | 75.00% | 89.39% | 90.15% |
| Liu lincal-URA | joint | 98.48% | 100.00% | 99.24% | 100.00% |
| Liu lincal-URA | gain_only | 74.24% | 69.70% | 68.18% | 68.18% |
| Liu lincal-URA | phase_only | 51.52% | 73.48% | 88.64% | 83.33% |
| Dillon omnical-URA | joint | 98.48% | 100.00% | 99.24% | 100.00% |
| Dillon omnical-URA | gain_only | 74.24% | 69.70% | 68.18% | 68.18% |
| Dillon omnical-URA | phase_only | 51.52% | 73.48% | 88.64% | 83.33% |
| Weiss–Yeredor OWLS-URA | joint | 98.48% | 99.24% | 99.24% | 100.00% |
| Weiss–Yeredor OWLS-URA | gain_only | 74.24% | 87.88% | 90.91% | 90.91% |
| Weiss–Yeredor OWLS-URA | phase_only | 82.58% | 90.15% | 90.15% | 90.91% |

## Full grid at 24 hours: correct / 12

| Profile | Eb/N0 (dB) | SANAD LOCATE 2D | Dense planar LS | Liu logcal-URA | Liu lincal-URA | Dillon omnical-URA | Weiss–Yeredor OWLS-URA |
|---|---:|---:|---:|---:|---:|---:|---:|
| joint | -10 | 12 | 12 | 12 | 12 | 12 | 12 |
| joint | -7.5 | 12 | 12 | 12 | 12 | 12 | 12 |
| joint | -5 | 12 | 12 | 12 | 12 | 12 | 12 |
| joint | -2.5 | 12 | 12 | 12 | 12 | 12 | 12 |
| joint | 0 | 12 | 12 | 11 | 12 | 12 | 12 |
| joint | 2.5 | 12 | 12 | 11 | 12 | 12 | 12 |
| joint | 5 | 12 | 12 | 11 | 12 | 12 | 12 |
| joint | 7.5 | 12 | 12 | 11 | 12 | 12 | 12 |
| joint | 10 | 12 | 12 | 11 | 12 | 12 | 12 |
| joint | 12.5 | 12 | 12 | 11 | 12 | 12 | 12 |
| joint | 15 | 12 | 12 | 11 | 12 | 12 | 12 |
| gain_only | -10 | 10 | 9 | 8 | 9 | 9 | 12 |
| gain_only | -7.5 | 10 | 8 | 8 | 9 | 9 | 12 |
| gain_only | -5 | 10 | 8 | 8 | 8 | 8 | 12 |
| gain_only | -2.5 | 10 | 8 | 8 | 8 | 8 | 11 |
| gain_only | 0 | 10 | 8 | 8 | 8 | 8 | 11 |
| gain_only | 2.5 | 10 | 8 | 8 | 8 | 8 | 11 |
| gain_only | 5 | 10 | 8 | 8 | 8 | 8 | 11 |
| gain_only | 7.5 | 10 | 8 | 8 | 8 | 8 | 12 |
| gain_only | 10 | 10 | 8 | 8 | 8 | 8 | 11 |
| gain_only | 12.5 | 10 | 8 | 8 | 8 | 8 | 9 |
| gain_only | 15 | 10 | 8 | 8 | 8 | 8 | 8 |
| phase_only | -10 | 12 | 10 | 10 | 11 | 11 | 12 |
| phase_only | -7.5 | 12 | 10 | 10 | 11 | 11 | 12 |
| phase_only | -5 | 12 | 10 | 11 | 9 | 9 | 12 |
| phase_only | -2.5 | 12 | 10 | 11 | 9 | 9 | 11 |
| phase_only | 0 | 12 | 9 | 11 | 10 | 10 | 11 |
| phase_only | 2.5 | 12 | 9 | 11 | 10 | 10 | 11 |
| phase_only | 5 | 12 | 9 | 11 | 10 | 10 | 11 |
| phase_only | 7.5 | 12 | 9 | 11 | 10 | 10 | 11 |
| phase_only | 10 | 12 | 9 | 11 | 10 | 10 | 10 |
| phase_only | 12.5 | 12 | 9 | 11 | 10 | 10 | 10 |
| phase_only | 15 | 12 | 9 | 11 | 10 | 10 | 9 |

## Calibration error and coverage at +15 dB, joint fault, 24 hours

| Method | Median gain error (dB) | Median circular phase error (deg) | Prediction coverage | Phase coverage |
|---|---:|---:|---:|---:|
| SANAD LOCATE 2D | 0.104 | 0.624 | 100.0% | 100.0% |
| Dense planar LS | 0.104 | 1.262 | 100.0% | 100.0% |
| Liu logcal-URA | 0.211 | 0.731 | 100.0% | 100.0% |
| Liu lincal-URA | 0.149 | 0.763 | 100.0% | 100.0% |
| Dillon omnical-URA | 0.149 | 0.763 | 100.0% | 100.0% |
| Weiss–Yeredor OWLS-URA | 0.059 | 1.005 | 100.0% | 100.0% |

## Iterative solver convergence (fault cases, all SNR points/windows)

- Liu lincal-URA: mean reported convergence fraction 100.0%; iteration-cap results still scored, with convergence status retained.
- Dillon omnical-URA: mean reported convergence fraction 100.0%; iteration-cap results still scored, with convergence status retained.

## Reproducibility

- Paired trial rows including controls: 12,672.
- Development covariance SHA-256:
  - batch 0: `012d492522cbfaeb5a59bef81f34ee347abb1a1425b43d1ced812c11c1e7c56b`
  - batch 1: `9feb90a38e020ad1a7de126ddd1638b9176cdc69b4d0b5001a58dba4afc3b781`
  - batch 2: `cdf683af81c07c87e90c472dc200504fe7ad2c61e0192dca5b6e2f73748875d9`
- Frozen estimator SHA-256: `96e98b92b036d8fc83913381d6cd9bf698eea163ead868670fdb58d1c3a44ed3`.
- Literature implementation SHA-256: `a8db65718bb779fc37b121f0f3f04fcbb064627392f42309c30da1eb2ee378db`.
- Raw trials, timing, per-antenna results, all per-cell metrics, primary endpoint and hashes retained in author evidence archive.
- Required next step: run all 63 predeclared fresh batches after the original Colab finishes, with strict environment checks and exact input digest comparison. No official acceptance, universal SOTA, fault detection, or calibration recovery claim.
