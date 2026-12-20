# Planar extension: displacement-group phase regression

The rectangular array has M = R*C physical elements, positions (r_i,c_i)
in integer lattice coordinates, and a covariance model R_t ≈ D_t T_t D_t^H.
For an ideal uniform plane, T_t depends only on the two-dimensional spatial
displacement, not on either pair's absolute position. Unlike a one-dimensional
Toeplitz model, the planar covariance has redundant horizontal, vertical and
diagonal displacement groups. Irregular arrays or arbitrary flattening cannot
be treated as a 16-element line.

For each positive oriented displacement d, collect all pairs (i,j) with
p_j-p_i=d. Groups with one pair are uninformative and omitted. Normalize
coherence c_ij=R_ij/sqrt(R_ii R_jj); phase residual y is the principal phase of
c_ij relative to the complex group mean. Use a=min(|c_ij|,1)^2 when the
magnitude of the group mean is at least .10; else a=0.

For single candidate k, the template B_k has +1 at pairs starting at k and -1
at pairs ending at k. Project this template off the per-report and per-group
weighted constant. With group weight A=sum(a), z_k=sum(a B_k), then the
centered numerator and information are

    N_k = sum_t w_t sum_d [sum_i a_i y_i B_ik - z_k sum_i(a_i y_i)/A]
    I_k = sum_t w_t sum_d [sum_i a_i B_ik^2 - z_k^2/A]

Zero-weight groups contribute zero. The implementation evaluates these
sufficient statistics without building a dense time-by-pair-by-element
centered tensor. Phase hypothesis phi_k=N_k/I_k for positive information
above 1e-10. Gain is the exponential time-weighted log diagonal contrast to
all other elements: g_k=sum_t w_t [10log10(R_kk)-mean_{j!=k}10log10(R_jj)].
Weights w_t are normalized .95^age over available reports. Score is
hypot(g_k/.5, phi_k sqrt(I_k/max_j(I_j))/5); undefined phase contributes zero.
The global maximum selects a single element over the full panel; it does not
need a known row or column. No estimator labels or reference covariance enter
the method.

For constant ideal single-element phase, consistent unwrapped residuals
and sufficient information, the correct candidate exactly recovers the
relative phase. The centered numerator is its weighted-template inner
product with the candidate template; Cauchy-Schwarz bounds the
information-normalized phase score by the true template's score. Strict
phase-only identification needs noncollinear observable templates. A
common phase and common gain are indistinguishable from nuisance covariance
scale/phase; an affine phase ramp over both array axes is also a gauge.
The estimator does not recover absolute calibration, multiple faults,
arbitrary nonuniform arrays, or distinguish environmental mismatch from
hardware drift in all cases. In particular 2x2 phase-only templates can be
ambiguous. It always returns a candidate on valid nonempty observations:
this is conditional localization, not a fault detector or calibrated
confidence estimate.
