# Proposal: RF Antenna-Array Drift Localization — a new Sionna Bench task

**Proposed by:** Majdi Shokri (SANAD)  
**Status:** maintainer discussion draft; verified 63-batch confirmatory results available; published-comparator confirmation in progress. Not an NVIDIA-endorsed benchmark or upstream PR.  
**Code:** [SANAD LOCATE 2D](https://github.com/majdishokri/SANAD-LOCATE-2D) (Apache-2.0)  
**Reviewed upstream:** [NVlabs/sionna-bench, revision 9aa9d0c](https://github.com/NVlabs/sionna-bench/tree/9aa9d0c72871f97840295ebaba28c8822897bf7e)

## 1. Motivation

Antenna-array gain/phase calibration is an established problem in next-generation radio systems. Element-specific drift changes the spatial response and can impair precoding and sensing. We propose a reproducible **diagnostic**, not a replacement for the existing MIMO-OFDM channel-estimation benchmark. Existing estimators estimate the effective propagation/channel response; this task asks which antenna element exhibits relative RF-chain drift, while propagation varies and the true clean channel is unavailable. A standardized comparison can help quantify this physical-layer diagnostic capability before a larger self-calibration/recovery track is introduced.

## 2. Initial challenge (Tier A)

Localize a single drifting element of a known suspect rectangular panel. Candidate set: all 16 antenna elements at once. Inputs are only chronological noisy pilot-derived covariance reports and the antenna coordinate mapping. Each method outputs the global element index (or abstention), relative gain and phase estimate vector, and optional confidence/score. No true channel, known row, label, external calibration source, oracle fault magnitude, or healthy reference observation is available during inference.

Clean channels/OFDM resource grid and Eb/N0 convention come directly from the pinned shared Sionna Bench source. The model injects one relative RF drift into generated pilot measurements, with the conversion from pilot samples to covariance applied identically to all methods. The simulator knows the drift index and magnitude solely for scoring.

The task has unavoidable gauge ambiguities (overall amplitude, overall phase, both planar phase slopes), as in established redundant-array calibration. It is impossible to identify arbitrary absolute calibration without additional constraints. Consequently, evaluate a *relative single-element* deviation. The task is conditional fault localization, not healthy-versus-faulty detection.

## 3. Proposed reproducible protocol

| Item | Proposed fixed setting |
|---|---|
| Channel and RF configuration | Existing 3GPP UMi configuration: TR 38.901 v19.2, 2.6 GHz, 4×4 half-wave single-V BS panel, 4 single-stream UEs, uplink, 3 km/h |
| OFDM | 624 subcarriers (52 PRBs), 14 symbols, pilot indices 2 and 11, 1,248 active pilot REs/report |
| Eb/N0 | −10 to +15 dB, 2.5-dB steps; full 11 points |
| Monte Carlo budget | 63 batches × 4 trajectories = 252 trajectories per profile/window/Eb/N0; independent batch 63 clusters |
| Fresh confirmation | Fixed seed 20261220 + batch + 63 × report, 6,048 distinct batch-report seeds; disjoint from earlier runs using base 2026 |
| Report windows | 12, 24, 48, 96 reports at nominal 15-minute spacing; 80-report drift ramp, 5% missing |
| Drift profiles | Signed 0.3–0.8 dB gain and/or signed 3–8° phase; joint, gain only, phase only, matched healthy controls |
| Noise | Same transmitted pilots; independent pre/post drift noise draws, each allocated half canonical noise variance; paired by trajectory/profile/SNR/method |
| Versioning | Strict reviewed Python 3.12; Sionna 2.1.x, Torch 2.11.0, NumPy 2.4.4, SciPy 1.17.1; pinned source, input covariance digest, manifest, frozen method hash |
| Training/tuning | None for the proposed methods. Any future tuning must use a separately documented validation dataset, never the confirmatory test set. |

The trajectory represents repeated independent UMi channel drops, not continuous measured 24-hour propagation. The longitudinal drift law is a new-task synthetic stressor, not part of the upstream MIMO-OFDM evaluation. Each SNR and method observes paired underlying channel/noise realization. The predeclared fresh seed differs from upstream default 2026; exact official replicates can be defined with maintainers separately. No claim of hardware validity or official leaderboard compliance is made.

## 4. Baselines and evidence

Proposed first comparator set: published redundant calibration objectives (Liu logcal and lincal, Dillon omnical), Weiss–Yeredor full-covariance OWLS, a transparent dense planar LS and simple gain-only reference, plus SANAD LOCATE 2D. All literature implementations are original planar temporal adaptations for the shared inputs, **not authors' original software or universal best methods**. See [published comparator methods and limitations](PUBLISHED_COMPARATORS.md).

LOCATE uses sparse single-element hypotheses with coherence-weighted nuisance elimination; it differs from dense estimation of calibration vectors. This is an empirical comparison, not a novelty or dominance claim without independent results. More recent ULA maximum-likelihood and reference-assisted methods require an appropriate planar/observation model before inclusion, and the benchmark should welcome them.

The [completed independent fresh-seed confirmatory experiment](FRESH63_RESULTS.md) used the prescribed dependency versions (Sionna 2.1.0, Torch 2.11.0+cu126, NumPy 2.4.4, SciPy 1.17.1) on a Tesla T4 simulation runtime with CPU inference. All 63 batches, 252 trajectories per cell, 6,048 distinct seeds, 16 planted indices, and 133,056 paired method-trials including healthy controls were verified. An independent audit checked archive hashes, config and seed fingerprints, regenerated labels/missing masks, trial keys, accuracy, bootstrap intervals and per-antenna/confusion counts. See [complete aggregate cells](FRESH63_CELL_COUNTS.csv) and [provenance](FRESH63_PROVENANCE.json).

**Confirmed results:** Equal mean over all 11 Eb/N0 settings, 96-report terminal window.

| Method | Joint drift | Gain only | Phase only | Median CPU time (96 reports) |
|---|---:|---:|---:|---:|
| SANAD LOCATE 2D | 98.70% | 91.05% | 93.87% | 3.925 ms |
| Dense planar LS | 95.96% | 86.29% | 86.90% | 3.200 ms |
| Power only | 91.13% | 91.13% | 6.28% | 0.210 ms |

The predeclared primary endpoint (joint drift) yielded a 95% batch-cluster bootstrap confidence interval of 97.37–99.75% for LOCATE, and a paired improvement of +2.74 percentage points against dense LS (95% paired CI +1.15 to +4.55 pp, 1,000 resamples over 63 independent batch clusters). The phase/gain-only results and latency are secondary descriptive results. The power-only reference marginally leads gain-only accuracy and both simpler references are faster. There is no claim of uniform superiority.

The earlier [three-batch study](DEVELOPMENT_RESULTS.md) and [six-method exploratory literature comparison](PUBLISHED_DEVELOPMENT_RESULTS.md) used 12 trajectories per cell and noncanonical local package versions; they are kept separate from confirmed results. In the exploratory comparison, several calibrators tied the 100% combined-drift result, LOCATE reached 100% phase-only, and OWLS led gain-only. The [separate fresh 63-batch literature comparison](../notebooks/SANAD_LOCATE_2D_Published_Comparison_Fresh63.ipynb) is in progress. It regenerates paired input covariances, verifies original digests by default, and reruns every compared method, including frozen LOCATE. No full-run literature ranking is asserted until those results have been independently audited.

## 5. Metrics and statistical plan

- Primary: joint-drift conditional top-1 accuracy at 96 reports, equal average over all 11 Eb/N0 settings. Paired differences against each predeclared baseline; 95% batch-cluster bootstrap intervals (1,000 resamples over 63 batches). Avoid independent-treatment of repeated SNR/window/profile samples; report all curves, not best cells.
- Secondary: conditional top-1 for every profile/window/Eb/N0, per-element accuracy and confusion, absolute gain/circular phase error at the true index even when mislocalized, prediction/phase coverage, convergence/iteration counts. Healthy control scores are descriptive, not FAR, unless thresholds are independently calibrated.
- Computational performance: warmed method-only CPU latency median and p95; the completed confirmatory run times each window separately, while the literature follow-up times all four windows together. Fixed BLAS thread count, randomized method order, same hardware, separate from GPU channel generation. Do not compare different timing units directly.
- Reproducibility: paired covariance hashes, exact seed schedule, original code hashes, package/device versions, config snapshots, per-trial evidence, and explicit full/partial states. Generated results remain external; accepted upstream maintainers generate leaderboard outputs under their agreed protocol.

## 6. Roadmap and review questions

1. Approve or refine a distinct RF diagnostic benchmark identifier and optional independent-reference calibration track. Define accepted input/metric schema and uncertainty conventions.
2. Establish independent simulation seeds, one-factor perturbations and baseline reproduction review. Add alternate channels, larger 8×8/16×16 geometry, cross-polarization, irregular or nonredundant panels, correlated/multiple drifts and confounders (blockage, mutual coupling, motion, hardware nonlinearity). Require explicit abstention and independently calibrated FAR/recall in an unknown-health extension.
3. Add calibration/correction as a separate Tier B: apply estimated inverse gain/phase under observability constraints and measure pre/post beamformed SINR, channel NMSE, BER/BLER, residual calibration error, EVM, energy/latency and safe fallback. This is needed before claiming self-healing; hardware and OTA validation remain future work.
4. Ask maintainers whether the benchmark task fits the roadmap, which data generation and metrics they prefer, and which baseline authors or experts they recommend inviting. No request to rank LOCATE on the existing channel-estimation leaderboard.

## 7. Proposed GitHub discussion text

**Title:** Proposal: new RF antenna-array gain/phase drift localization benchmark

Hello Sionna Bench maintainers,

Following the shared MIMO-OFDM channel estimation framework, I would like to propose a distinct blind RF diagnostic task: identifying a relatively drifting antenna element across a planar array using noisy pilot-derived covariance reports, without access to the true channel or a known fault row. The work reuses the pinned 3GPP UMi source, OFDM grid, paired Monte Carlo structure, and 63×4 sample budget. It adds explicit injected drift, longitudinal report windows, transparent literature-calibration baselines and diagnostic-specific metrics.

I have prepared an Apache-2.0 implementation and reproducible protocol in [SANAD-LOCATE-2D](https://github.com/majdishokri/SANAD-LOCATE-2D). The completed, independently audited 63-batch fresh-seed experiment achieved 98.70% mean conditional top-1 on joint gain/phase drift (95% bootstrap CI 97.37–99.75%), +2.74 percentage points over dense planar LS (paired 95% CI +1.15 to +4.55 pp). Gain-only and phase-only accuracy were 91.05% and 93.87%, respectively. The full literature-derived URA comparison is in progress; these results are not a new official leaderboard or an assertion of universal superiority. [Verified results](https://github.com/majdishokri/SANAD-LOCATE-2D/blob/main/docs/FRESH63_RESULTS.md).

Would this be appropriate for Sionna Bench's future benchmark roadmap? I welcome guidance on the input contract, metrics, baseline eligibility, and preferred integration path before submitting any new-task PR.

Best regards,  
Majdi Shokri
