# Literature-derived blind calibration baselines

**Scope.** The diagnostic input is a chronological sequence of 16×16 pilot-derived sample covariance matrices and known panel coordinates. No true channels, calibrated reference antennas, source angles, fault identity, gain/phase truth, or additional RF measurements are supplied to any method. Published algorithms that require such side information are not compared directly.

The following are independent, Apache-2.0 implementations of published mathematical objectives, **not verbatim authors' implementations or validated replicas of their original experiments**. The cited papers are not fault-localization leaderboards. These are strong representative alternatives; there is no established global "best" under this new task.

| Name | Published work | Task adaptation |
|---|---|---|
| Liu logcal-URA | Liu, Tegmark, Morrison, Lutomirski & Zaldarriaga, *Precision calibration of radio interferometers using redundant baselines*, MNRAS 408, 2010, [DOI](https://doi.org/10.1111/j.1365-2966.2010.17174.x), §2.3–2.6 | Weighted log magnitude and locally unwrapped phase, full 2D lag groups, one independent nuisance visibility per lag/report, off-diagonals |
| Liu lincal-URA | Same paper, §2.7–2.8 | Complex correlation-domain Gauss–Newton iteration, nuisance visibilities eliminated via Schur projection, 12 iterations maximum, 1e-7 tolerance and backtracking; logcal initialization or data-only zero initialization |
| Dillon omnical-URA | Dillon et al., *Redundant-baseline calibration of the Hydrogen Epoch of Reionization Array*, MNRAS 499, 2020, [DOI](https://doi.org/10.1093/mnras/staa3001), §2.2.3 | Damped parallel coordinate fixed point on the same complex objective, conditional nuisance update, damping 0.4, 100 iterations maximum, 1e-7 relative change, data-only initialization |
| Weiss–Yeredor OWLS-URA | Weiss & Yeredor, *Asymptotically Optimal Blind Calibration of Uniform Linear Sensor Arrays for Narrowband Gaussian Signals*, IEEE TSP 68, 2020, [DOI](https://doi.org/10.1109/TSP.2020.3014610), [preprint](https://arxiv.org/abs/2008.13091), eqs. (18)–(29) | Full covariance-weighted log-domain estimator, 1D Toeplitz keys replaced by signed 2D displacement groups, diagonal log power included, per-report independent lag intercepts |

Each method estimates relative gain and phase. All are adapted to a single-element decision only after estimation. The full array is used; no fault-row or fault-index oracle. All dense methods remove the common log-gain, common phase and both planar phase slopes by orthogonal projection, then apply the same single-fault diagonal-leverage correction and physical gain/phase normalization (0.5 dB and 5 degrees) used for the original dense reference. LOCATE's existing method and decision are frozen and not modified. The other published adaptation parameters are fixed before evaluating their benchmark results.

## Model and implementation

At report t, the measured off-diagonal covariance is approximately

    R_t[i,j] = g_i conjugate(g_j) T_t[lag(i,j)] + error.

The dense calibrators use a common terminal-relative calibration vector within the requested observation window, with one independently fitted nuisance covariance per report. This accommodates changing unknown channel correlations without using channel truth. All apply the same 0.95 exponential weights over valid reports as frozen LOCATE; reports are normalized by their own mean power for the cross-correlation objectives. This is an explicit temporal adaptation, not a claim that the original papers solved the 24-hour drift problem.

**Logcal.** Independent linear log-amplitude and locally relative phase equations use weight proportional to squared observed cross-correlation magnitude. The per-report lag term is eliminated from the weighted normal equations rather than fitted across unrelated drops, optimizing the same weighted linear objective.

**Lincal.** Conditional complex visibility for a given gain vector is solved exactly by least squares per lag and report. The gain/phase Jacobian is projected out of the lag nuisance columns, and Gauss–Newton updates minimize the complex residual. Reported convergence status and actual iteration count are retained; capped iterates remain valid estimates, not falsely certified as converged.

**Omnical.** The damped conditional gain and visibility updates operate on the complex objective; the same relative gauges are restored after updates. This is a planar temporal adaptation of the HERA solver, not the HERA delay/firstcal pipeline.

**Full OWLS.** Use the full real covariance of Hermitian log-covariance errors, not diagonal magnitude weights. For proper Gaussian snapshots, the covariance of the sample-covariance perturbation has operator C(E) = R E R / T on Hermitian matrices. Linearizing the elementwise log gives δR = R ⊙ δlogR. The metric induced by the inverse of C is equivalently

    T || L^{-1} (R ⊙ δlogR) L^{-H} ||_F^2,   R = LL^H.

The implementation whitens every Hermitian design column by L, uses real nonredundant Hermitian coordinates (sqrt(2) factors on off-diagonals), and eliminates the per-report nuisance design by a Schur complement. Per-report nuisance intercepts absorb the first-order common real-log bias; identical nominal sample counts cancel. Priors are not used. The asymptotic Gaussian/i.i.d. assumptions of the ULA paper do **not** strictly hold for correlated OFDM pilot observations, evolving propagation or split pre/post gain noise; OWLS here is a plug-in planar research adaptation, not guaranteed optimal. Tiny regularization is used only if Cholesky fails.

## Additional relevant literature and eligibility

- Panchagatti, Gerstoft & Weiss, *Optimal Blind Calibration of Uniform Linear Arrays*, EUSIPCO 2025, [DOI](https://doi.org/10.23919/EUSIPCO63237.2025.11226121): iterative Fisher-scoring MLE reported to beat ULA OWLS under its model. A justified URA/dynamic extension is future work, rather than mislabeling a 1D algorithm as a direct competitor.
- Guo et al., *Low-Complexity 2D DOA Estimation and Self-Calibration for Uniform Rectangle Array with Gain-Phase Error*, Remote Sensing 2022, [DOI](https://doi.org/10.3390/rs14133064): uses auxiliary elements and joint DOA structure, different measurements. Not a fair same-input baseline.
- IEEE T-AES, *Blind Array Calibration of Mutual Coupling, Phase, and Gain for Automotive Radar*, 2024, [article](https://ieeexplore.ieee.org/document/10330078): target/scenario-specific radar observations and mutual coupling task. Consider in a separate radar or reference-assisted track.

## Fair timing and reporting

All methods return all four windows on the same input, timing in randomized method order with one warm-up per batch. The OWLS implementation reuses per-report sufficient statistics across windows; total time for **all four windows** is the measured quantity. Never compare these numbers to earlier single-window latency. BLAS threads are fixed to one. Local development batches may run concurrently, so exploratory timing is descriptive. The full follow-up uses one process and a locked hardware profile. Abstention is incorrect for conditional localization; healthy scores are not a false-alarm rate.

Run the four new unit tests (all 16 indices × 3 fault profiles, permuted positions, missing reports, explicit Wishart inverse metric) with:

    python -m unittest discover -s research/tests -v

New category approval and confirmation on 63 fresh batches are still required. No SOTA or hardware/self-healing claim.
