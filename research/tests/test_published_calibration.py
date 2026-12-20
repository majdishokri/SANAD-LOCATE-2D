# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
import unittest
import numpy as np
from research.published_calibration import METHODS, estimate_all_windows, design, _hermitian_vectors
class TestPublishedAdaptations(unittest.TestCase):
    def setUp(self):
        self.p=np.indices((4,4)).reshape(2,-1).T
        d=self.p[:,None,:]-self.p[None,:,:]
        self.r=.82**abs(d[...,0])*.73**abs(d[...,1])*np.exp(1j*(.21*d[...,0]-.36*d[...,1]))
    def test_all_16_candidates_and_fault_profiles(self):
        for name in METHODS:
            for k in range(16):
                for g,phi in [(.6,-6),(-.6,0),(0.,6)]:
                    D=np.ones(16,complex);D[k]=10**(g/20)*np.exp(1j*np.deg2rad(phi))
                    r=D[:,None]*self.r*D.conj()[None,:]
                    pred=estimate_all_windows([r,r,None,3*r],self.p,name,(4,))[4]
                    self.assertEqual(pred["antenna"],k,(name,k,g,phi))
                    self.assertAlmostEqual(pred["gain_db"][k],g,places=5)
                    self.assertAlmostEqual(pred["phase_deg"][k],phi,places=5)
    def test_permuted_geometry(self):
        D=np.ones(16,complex);D[9]=10**(.6/20)*np.exp(.08j)
        r=D[:,None]*self.r*D.conj()[None,:]
        perm=np.random.default_rng(2).permutation(16)
        for name in METHODS:
            a=estimate_all_windows([r]*4,self.p,name,(4,))[4]
            b=estimate_all_windows([r[np.ix_(perm,perm)]]*4,self.p[perm],name,(4,))[4]
            self.assertEqual(perm[b["antenna"]],a["antenna"])
            np.testing.assert_allclose(a["distance"],b["distance"][np.argsort(perm)],atol=1e-5)
    def test_missing_all(self):
        for name in METHODS:self.assertIsNone(estimate_all_windows([None]*12,self.p,name,(12,))[12])
    def test_full_wishart_metric(self):
        # Verify whitening identity independently using the real covariance of
        # the Hermitian second-order statistic, not a diagonal approximation.
        rng=np.random.default_rng(33)
        for m in (4,):
            A=rng.normal(size=(m,m))+1j*rng.normal(size=(m,m))
            R=A@A.conj().T+np.eye(m)
            i,j=np.triu_indices(m,1)
            # An orthonormal real basis of Hermitian matrices.
            B=[]
            for k in range(m):
                d=np.zeros((m,m),complex);d[k,k]=1;B.append(d)
            for mode in (1,1j):
                for a,b in zip(i,j):
                    d=np.zeros((m,m),complex);d[a,b]=mode/np.sqrt(2);d[b,a]=mode.conjugate()/np.sqrt(2);B.append(d)
            B=np.array(B);C=_hermitian_vectors(R@B@R,i,j).T
            e=rng.normal(size=len(B));delta=np.einsum('k,kij->ij',e,B)
            L=np.linalg.cholesky(R);W=np.linalg.solve(L,np.eye(m));z=W@delta@W.conj().T
            np.testing.assert_allclose(e@np.linalg.solve(C,e),np.vdot(z,z).real,rtol=1e-10)
if __name__=="__main__":unittest.main()
