# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Transparent full-panel baselines and optional private V2 adapter."""
import hashlib,importlib.util
from pathlib import Path
import numpy as np
from sanad_locate_2d import locate_2d
from sanad_locate_2d.estimator import _displacement_design
V2_SHA="a20828b1286cff3a4f22546e6bea2bbc21ab2c10f5022c8d07fe92c178632a9a"
def _prepare(reports):
    r=[x for x in reports if x is not None]
    if not r:return None
    R=np.array(r,complex);m=R.shape[-1];w=.95**np.arange(len(R)-1,-1,-1,dtype=float);w/=w.sum()
    p=R.diagonal(axis1=-2,axis2=-1).real;x=10*np.log10(p);g=w@(x-x.mean(1,keepdims=True))*m/(m-1)
    return R,w,p,g
def power_only(reports,positions):
    q=_prepare(reports)
    if q is None:return None
    _,_,_,g=q;score=abs(g)/.5;return dict(antenna=int(np.argmax(score)),gain_db=g,phase_deg=np.full(len(g),np.nan),distance=score)
def dense_planar_ls(reports,positions):
    q=_prepare(reports)
    if q is None:return None
    R,w,p,g=q;m=len(g);H=np.zeros((m,m));b=np.zeros(m)
    for i,j,B,_ in _displacement_design(tuple(map(tuple,positions.tolist()))):
        A=B-B.mean(0);c=R[:,i,j]/np.sqrt(p[:,i]*p[:,j]);mean=c.mean(1);ok=abs(mean)>=.1
        if not ok.any():continue
        y=np.angle(c[ok]*np.exp(-1j*np.angle(mean[ok,None])),deg=True)
        H+=w[ok].sum()*(A.T@A);b+=A.T@(w[ok]@y)
    ph=np.full(m,np.nan)
    if np.linalg.matrix_rank(H)>=m-3:
        v=np.linalg.pinv(H,rcond=1e-10)@b
        X=np.c_[np.ones(m),positions];P=np.eye(m)-X@np.linalg.pinv(X)
        ph=(P@v)/np.diag(P)
    score=np.hypot(g/.5,np.nan_to_num(ph)/5);return dict(antenna=int(np.argmax(score)),gain_db=g,phase_deg=ph,distance=score)
def v2_row_scan(path):
    """Load user's external frozen V2, never redistribute its source."""
    p=Path(path)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=V2_SHA:raise ValueError("Frozen V2 hash mismatch")
    spec=importlib.util.spec_from_file_location("private_locate_v2",p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    def scan(reports,positions):
        m=len(positions);g=np.zeros(m);ph=np.full(m,np.nan);score=np.zeros(m)
        if not any(r is not None for r in reports):return None
        for row in sorted(set(positions[:,0])):
            ix=np.flatnonzero(positions[:,0]==row);ix=ix[np.argsort(positions[ix,1])]
            r=mod.locate_v2([None if a is None else a[np.ix_(ix,ix)] for a in reports])
            if r is None:continue
            g[ix],ph[ix],score[ix]=r['gain_db'],r['phase_deg'],r['distance']
        return dict(antenna=int(np.argmax(score)),gain_db=g,phase_deg=ph,distance=score)
    return scan
class LOCATE2D:
    def __call__(self,reports,positions):return locate_2d(reports,positions=positions)
class PowerOnly:
    def __call__(self,reports,positions):return power_only(reports,positions)
class DensePlanarLS:
    def __call__(self,reports,positions):return dense_planar_ls(reports,positions)
class FrozenV2RowScan:
    def __init__(self,path):self._scan=v2_row_scan(path)
    def __call__(self,reports,positions):return self._scan(reports,positions)
def methods(v2_path=None):
    out={"locate_2d":LOCATE2D(),"power_only":PowerOnly(),"dense_planar_ls":DensePlanarLS()}
    if v2_path:out["v2_row_scan"]=FrozenV2RowScan(v2_path)
    return out
