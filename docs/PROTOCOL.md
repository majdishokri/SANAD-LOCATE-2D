# Proposed full-panel Sionna Bench-aligned experiment

Reviewed upstream: https://github.com/NVlabs/sionna-bench/tree/9aa9d0c72871f97840295ebaba28c8822897bf7e.
Use the exact upstream UMi resource-grid and channel-source implementations,
including TR 38.901 v19.2, uplink 2.6 GHz, 4 single-antenna UEs, 4x4
half-wave single-V-polarization BS, 52 PRBs (624 subcarriers), 14 OFDM symbols,
orthogonal Kronecker pilots on indices 2 and 11, 15 kHz subcarrier spacing,
path loss and shadowing disabled. Generate actual clean received pilot
samples, divide by transmitted orthogonal pilot symbols, and inject one
global-element drift before half of the receiver noise:
Y = D(X+N_pre)+N_post. Post/pre independent unit complex Gaussian noises
are scaled using upstream ebnodb2no and the canonical MCS/OFDM parameters.
This is a pilot-only observation task and the Eb/N0 axis references the
upstream full-grid noise convention, not a bit/LDPC evaluation.

Use all 11 Eb/N0 points (-10 to +15 dB in 2.5 dB increments), 63 batches ×
4 trajectories, seeds independently address each report:
2026 + batch_index + 63 * report_index, setup seed 42. One 96-report
trajectory per batch element (independent channel drops, nominal 15 min
aggregates, not continuous mobile-channel tracking). For each trajectory
select one global antenna randomly from all 16; drift sign random, final
gain 0.3–0.8 dB and/or phase 3–8°, ramp 80 reports, 5% missing. Three
profiles joint/gain-only/phase-only, identical fault index, channel
samples, unit noise draws and missing mask across profiles/Eb/N0/methods.
252 faulty cases per profile/window/Eb/N0 and 252 matched healthy
controls in full run. Windows 12/24/48/96 reports; all end at the final
report. Accuracy is conditional on a known faulty **panel**, not on a
known row. All 16 candidates are available for every method.

Shared methods: LOCATE 2D, global log-power only, and simple dense
lag-centered planar LS with affine phase-gauge projection. An optional
external private V2 comparator applies the unchanged 1D V2 separately
to each of four horizontal rows, picks the largest score across all rows
(no row oracle). Its scores are not calibrated across rows. This is an
adapted reference, not a new V2 version; original private code is not
included. Dense planar LS is transparent, not a published OWLS reproduction.

Report conditional top-1, circular phase and absolute gain error at true
element (including mislocalized cases), prediction/phase coverage, healthy
score p99 (NOT a false-alarm rate), method-only median/p95 CPU time, and
paired accuracy delta against dense planar LS. Paired cluster bootstrap
with 1,000 resamples clusters by Monte Carlo batch (63 clusters full).
Shared covariance and observation manifests are fingerprinted. Upstream
result store writes config.json/results.json/metric NPZ under distinct
scenario ID; CSV/manifest local evidence. No generated data or outputs
are submitted to the upstream repository.

Full run requires Python 3.12, Sionna >=2.1,<2.2, Torch 2.11.0, NumPy
2.4.4, SciPy 1.17.1 and pinned Sionna Bench source; do not use an environment
mismatch for canonical claims. A reduced development run may use the
existing local versions, flagged as such and separated in the smoke result
tree. Comparisons from a few independent batches are exploratory only.
Published calibration baselines and unseen independent confirmation still
needed before any state-of-the-art claim. New-task scope/metrics require
maintainer agreement; existing NVIDIA channel-estimation PR rules do not
admit this algorithm as a direct channel estimator.
