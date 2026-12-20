# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Optional Sionna adapter tests; no propagation simulation required."""
import unittest
import numpy as np
try:
    from benchmark.observations import covariance_terms,drift_covariance
except ModuleNotFoundError:
    covariance_terms=None

@unittest.skipIf(covariance_terms is None,"Install the pinned Sionna Bench environment for adapter tests")
class ObservationTests(unittest.TestCase):
    def test_covariance_exact_against_direct_samples(self):
        rng=np.random.default_rng(13)
        def z():return (rng.normal(size=(16,125))+1j*rng.normal(size=(16,125)))/np.sqrt(2)
        X,P,Q=z(),z(),z();terms=covariance_terms(X,P,Q)
        for n in (.01,.1,1.,10.):
            for k in (0,6,15):
                d=np.ones(16,complex);d[k]=10**(.7/20)*np.exp(1j*.1)
                y=d[:,None]*(X+np.sqrt(n*.5)*P)+np.sqrt(n*.5)*Q
                direct=y@y.conj().T/y.shape[1]
                actual=drift_covariance(terms,n,d)
                np.testing.assert_allclose(actual,direct,atol=1e-12,rtol=1e-12)
                self.assertGreater(np.linalg.eigvalsh(actual).min(),-1e-12)
if __name__=='__main__':unittest.main()
