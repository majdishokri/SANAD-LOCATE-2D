# SANAD LOCATE 2D

Training-free, non-iterative single-element relative RF gain/phase drift
localization across rectangular planar antenna arrays, by Majdi Shokri.

**Version 0.1.0** · Apache-2.0 · Proposed research benchmark (not NVIDIA-endorsed).

A 4×4 planar array has 16 global antenna candidates. LOCATE 2D groups
redundant covariance pairs by their full two-dimensional displacement,
projects out unknown phase per group, and pools coherence-weighted
single-element hypothesis statistics. It uses the full covariance instead
of treating the plane as a line, or requiring a known row. The earlier
private 1D LOCATE V2 is unchanged and is not distributed here.

## Scientific preprint

M. Shokri, *SANAD LOCATE 2D: Training-Free Localization of Single-Element RF Gain and Phase Drift in Uniform Rectangular Arrays*, author preprint, version 1.0, Zenodo, 21 December 2026. [DOI: 10.5281/zenodo.25471880](https://doi.org/10.5281/zenodo.25471880) (CC BY 4.0; not peer reviewed).

The preprint license applies to the article; the frozen implementation remains Apache-2.0. The article includes the original 63-batch study, the historical literature comparison and two disjoint held-out cohorts. [Versioned research evidence](docs/heldout126/README.md).

## Algorithm usage

Python 3.12, NumPy.

    pip install -e .
    python -m unittest discover -s tests -v

    from sanad_locate_2d import locate_2d
    result = locate_2d(reports, shape=(4, 4))
    print(result["antenna"])   # global input-matrix index, 0..15

Provide integer row/column coordinates via positions= when the covariance
matrix is not in row-major order. Missing reports are None. Output phase
can be NaN for unobservable hypotheses. It localizes one element in a
known suspect panel; it is not a detector or absolute/multi-fault calibrator.

## Verified full fresh-seed results (63/63 batches)

**98.70%** combined gain/phase drift localization, averaged across the full −10 to +15 dB grid at 96 reports (24 h nominal); 252 trajectories per cell, 95% batch-cluster bootstrap CI 97.37–99.75%. Paired improvement over dense planar LS: **+2.74 pp** (95% paired CI +1.15 to +4.55 pp). Gain-only: 91.05%; phase-only: 93.87%. LOCATE median CPU latency at 96 reports: 3.925 ms (dense LS 3.200 ms).

[Full verified results](docs/FRESH63_RESULTS.md) · [All 132 aggregate cells](docs/FRESH63_CELL_COUNTS.csv) · [Reproduction provenance](docs/FRESH63_PROVENANCE.json). The independent evidence audit passed all trial and metric checks. The separate 63-batch comparison and the subsequent held-out UMi/UMa evaluation are complete; see the evidence below. No universal superiority or official NVIDIA acceptance claim.

## Held-out 126-batch scientific evidence (21 December 2026)

On two disjoint 63-batch cohorts, frozen LOCATE 2D achieved **98.16% UMi / 99.57% UMa** conditional joint-drift localization, versus **100% / 100%** for the sparse OWLS adaptation. Median method-only CPU time for all four terminal windows was **8.12× / 8.08× shorter** for LOCATE (12.27/12.30 ms versus 99.60/99.44 ms). The exact paired sign-flip sensitivity test did not establish the UMi accuracy gap after familywise adjustment (p=0.125); the locked bootstrap favored sparse OWLS there. Neither method is a universal winner.

[Reproducible evidence and audit instructions](docs/heldout126/README.md) · [Download compact evidence ZIP](docs/heldout126/SANAD_LOCATE_2D_Heldout126_Evidence.zip) · [Primary comparison](docs/heldout126/primary_comparison.csv) · [Exact batch-level sensitivity](docs/heldout126/batch_sensitivity.csv). The archive includes 72,072 primary trial records, pinned reproducibility code and aggregate metrics. All results are simulated; the estimator is unchanged.

## Full fresh-seed Colab

[Open the 63-batch GPU notebook in Google Colab](https://colab.research.google.com/github/majdishokri/SANAD-LOCATE-2D/blob/main/notebooks/SANAD_LOCATE_2D_Fresh_Sionna_Bench.ipynb). It uses an independent predeclared seed range, the exact reviewed dependency constraints, Drive checkpoints, 252 trajectories per cell, and auditable evidence export. This is a new-task experiment, not an official NVIDIA channel-estimation leaderboard run.

## Sionna Bench-aligned test

See [scientific mathematics](docs/MATHEMATICS.md), [protocol](docs/PROTOCOL.md) and
[development results](docs/DEVELOPMENT_RESULTS.md) (3/63 batches, exploratory).
The benchmark uses the upstream channel source, exact UMi resource grid,
pilot measurements, paired noise/Eb/N0 and the result store. It is a new-task
prototype, not the existing channel estimator leaderboard. Full 63-batch
evaluation is computationally expensive and requires the upstream pinned
environment:

    git clone --recurse-submodules https://github.com/NVlabs/sionna-bench.git
    cd sionna-bench
    git checkout 9aa9d0c72871f97840295ebaba28c8822897bf7e
    pip install -e .

From this repository root with the same Python environment:

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    python -m benchmark.run_benchmark --device cuda:0 --cache-dir inputs/full --output-dir outputs/full

For a separately labeled small development run use --development-batches 1.
An optional --v2-path points to an external frozen private V2 file; the
runner verifies its SHA-256 and evaluates a four-row scan (not a row oracle).
No private source is packaged. No algorithm fitting or test-label tuning
occurs. Results are generated locally, not included in an upstream PR.

## Published-method comparison and proposed benchmark

[Published comparator derivations](docs/PUBLISHED_COMPARATORS.md) · [Exploratory development comparison](docs/PUBLISHED_DEVELOPMENT_RESULTS.md) · [NVIDIA benchmark proposal](docs/NVIDIA_BENCHMARK_PROPOSAL.md). [Open the fresh 63-batch published-method comparison in Colab](https://colab.research.google.com/github/majdishokri/SANAD-LOCATE-2D/blob/main/notebooks/SANAD_LOCATE_2D_Published_Comparison_Fresh63.ipynb) **Both the historical comparison and the held-out follow-up are complete.** This is a separate comparison using regenerated paired observations; it does not alter the completed run or frozen estimator.

## Scope

The algorithm assumes a complete rectangular lattice and one relatively
drifting element; common gain and planar phase-ramp gauges remain
unidentifiable in general. Results are conditional on sufficient coherence
and simulated drift. The separate held-out study evaluates a fixed external historical-score threshold; LOCATE itself is not a deployable detector. No multi-fault, OTA, NMSE, BER, BLER,
or official NVIDIA benchmark claims. Maintainer approval is needed for
a distinct RF-array diagnostic benchmark.

License: [Apache-2.0](LICENSE).
