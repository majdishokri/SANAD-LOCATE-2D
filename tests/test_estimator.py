# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
import unittest
import numpy as np
from sanad_locate_2d import locate_2d,grid_coordinates

def covariance(shape=(4,4)):
    p=grid_coordinates(shape);d=p[:,None,:]-p[None,:,:]
    return (.82**np.abs(d[...,0])*.73**np.abs(d[...,1])
            *np.exp(1j*(.21*d[...,0]-.36*d[...,1])))

def inject(R,k,g,ph):
    d=np.ones(len(R),complex);d[k]=10**(g/20)*np.exp(1j*np.deg2rad(ph))
    return d[:,None]*R*d[None,:].conj()

class Tests(unittest.TestCase):
    def test_all_elements_all_profiles(self):
        for shape in [(2,2),(3,3),(4,4),(3,5)]:
            r=covariance(shape)
            for k in range(len(r)):
                for g,ph in [(.6,6.),(-.6,-6.),(.6,0.),(0.,6.),(0.,-6.)]:
                    if shape==(2,2) and g==0: continue # 2x2 phase-only ambiguity can occur
                    with self.subTest(shape=shape,k=k,g=g,phase=ph):
                        out=locate_2d([inject(r,k,g,ph)]*4,shape=shape)
                        self.assertEqual(out["antenna"],k)
                        self.assertAlmostEqual(out["gain_db"][k],g,places=10)
                        self.assertAlmostEqual(out["phase_deg"][k],ph,places=9)
    def test_shuffled_positions(self):
        r=inject(covariance(),9,-.5,5.)
        perm=np.random.default_rng(8).permutation(16);coords=grid_coordinates()[perm]
        a=locate_2d([r]*4);b=locate_2d([r[np.ix_(perm,perm)]]*4,positions=coords)
        self.assertEqual(perm[b["antenna"]],a["antenna"])
        np.testing.assert_allclose(a["distance"],b["distance"][np.argsort(perm)],atol=1e-11)
    def test_gain_and_common_scale(self):
        r=inject(covariance(),15,.5,5.)
        a=locate_2d([r,r]);b=locate_2d([.1*r,None,12*r])
        np.testing.assert_allclose(a["distance"],b["distance"],atol=1e-11)
    def test_low_coherence(self):
        r=inject(np.eye(16),5,.7,0.)
        a=locate_2d([r]);self.assertEqual(a["antenna"],5);self.assertTrue(np.isnan(a["phase_deg"]).all())
    def test_missing_invalid(self):
        self.assertIsNone(locate_2d([None,None]))
        with self.assertRaises(ValueError):locate_2d([np.eye(15)])
        with self.assertRaises(ValueError):locate_2d([np.eye(16)],positions=np.zeros((16,2)))
        with self.assertRaises(ValueError):locate_2d([np.zeros((16,16))])
    def test_sparse_statistics_equal_explicit_projection(self):
        from sanad_locate_2d.estimator import _displacement_design
        rng=np.random.default_rng(9);w=np.array([.2,.3,.5])
        for _,_,B,B2 in _displacement_design(tuple(map(tuple,grid_coordinates().tolist()))):
            a=rng.random((3,len(B)));y=rng.normal(size=a.shape);z=a@B;s=a.sum(1)
            BC=B[None,:,:]-z[:,None,:]/s[:,None,None]
            np.testing.assert_allclose(w@(a@B2-z*z/s[:,None]),np.einsum('t,tl,tlm,tlm->m',w,a,BC,BC),atol=1e-12)
            np.testing.assert_allclose(w@((a*y)@B-z*((a*y).sum(1)/s)[:,None]),np.einsum('t,tl,tl,tlm->m',w,a,y,BC),atol=1e-12)
if __name__=='__main__':unittest.main()
