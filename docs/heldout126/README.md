# SANAD LOCATE 2D v0.1.0 — held-out 126-batch evidence (21 December 2026)

Independent 4×4 simulated RF-chain drift localization study, not an official benchmark leaderboard, endorsement, or peer-reviewed result. Frozen SHA-256: 96e98b92b036d8fc83913381d6cd9bf698eea163ead868670fdb58d1c3a44ed3.

**Scientific preprint:** M. Shokri, *SANAD LOCATE 2D: Training-Free Localization of Single-Element RF Gain and Phase Drift in Uniform Rectangular Arrays*, author preprint, version 1.0, Zenodo, 21 December 2026. [DOI: 10.5281/zenodo.25471880](https://doi.org/10.5281/zenodo.25471880) (CC BY 4.0; not peer reviewed).

Two disjoint 63-batch cohorts (252 trajectories per cohort), 11 SNRs, 4 windows, 4 fault/healthy profiles, 13 methods, including 6 diagnostic ablations. Total 1,153,152 method-trial records, 288,288 timing records. Repeated conditions are not independent trajectories.

The archive contains:
- All 72,072 recorded primary joint-drift trial predictions/labels (96 reports, 13 methods, both scenarios), 1,638 paired method-by-batch counts, and 11,088 historical healthy LOCATE scores.
- All audited new aggregate metric, per-element, timing, window, detection and mismatch tables, completion hashes and exact run plan/provenance.
- The exact locked source archive and self-contained Colab for reproduction, pre-run protocol, record-level audit script/log, post-hoc exact sign-flip analysis and script.
- SHA256SUMS.txt for these public files.

Use Python 3.12, numpy and pandas to run `python verify_public.py` from the extracted archive. This recomputes primary rates, all paired cluster bootstrap intervals, sensitivity contrasts and historical healthy thresholds from public data. Full record-level audit requires the separate original evidence ZIP and original historical trials.csv; they are author-supplied supplementary material for reviewers, not part of this compact public subset. No raw covariance matrices are retained. Run the included notebook with the pinned environment to regenerate through the simulator.

Original evidence ZIP `SANAD_LOCATE_2D_IEEE_Reviewer_Fresh126_Evidence.zip` SHA-256:
`716cd7cd82e32fe4a8a9428842ff4a2d8df43f644b9bff9003e942a1e7911205`

The manuscript reports the 98.16%/99.57% LOCATE conditional joint localization and 100%/100% sparse-OWLS observed performance; LOCATE median method-only CPU time is around one-eighth of sparse OWLS. The primary bootstrap favors sparse OWLS in UMi, but the post-hoc exact paired sign-flip test does not retain that result under four-family adjustment (p=0.125). Neither method is a universal winner. The frozen code and pre-run settings were not changed.

[Download the compact evidence archive](SANAD_LOCATE_2D_Heldout126_Evidence.zip). ZIP SHA-256: `af464be2dfe5d3a1a3cf678e8d71e40d2360033026777367be3b24261fb1230c`.
