# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Training-free sparse relative drift localization on rectangular planar arrays.

Each candidate is a single-element hypothesis; this is a localizer, not a
detector or simultaneous dense multi-fault calibration solver.
"""
from functools import lru_cache
import numpy as np

ALPHA=.05
MIN_COHERENCE=.10
GAIN_UNIT_DB=.5
PHASE_UNIT_DEG=5.

def grid_coordinates(shape=(4,4)):
    if len(shape)!=2 or any(int(x)!=x or x<2 for x in shape):
        raise ValueError("Require rectangular array with at least 2 rows and columns")
    return np.indices(tuple(map(int,shape))).reshape(2,-1).T

def _validate_geometry(positions,m,shape):
    p=grid_coordinates(shape) if positions is None else np.asarray(positions)
    if p.shape!=(m,2) or not np.isfinite(p).all() or not np.all(p==np.round(p)):
        raise ValueError("Provide an integer row/column pair for every input element")
    p=p.astype(int);p-=p.min(axis=0)
    if len(np.unique(p,axis=0))!=m:
        raise ValueError("Element coordinates must be unique")
    count=p.max(axis=0)+1
    if min(count)<2 or int(np.prod(count))!=m:
        raise ValueError("Positions must form a complete rectangular lattice")
    return tuple(map(tuple,p.tolist()))

@lru_cache(maxsize=32)
def _displacement_design(positions):
    """Group distinct oriented pairs sharing the same 2-D displacement."""
    p=np.array(positions);m=len(p);groups={}
    for i in range(m):
        for j in range(i+1,m):
            d=p[j]-p[i];a,b=i,j
            if d[0]<0 or (d[0]==0 and d[1]<0):
                d=-d;a,b=j,i
            groups.setdefault(tuple(d),[]).append((a,b))
    out=[]
    for d,edges in sorted(groups.items()):
        if len(edges)<2:continue  # one pair cannot eliminate lag nuisance phase
        i,j=np.asarray(edges).T
        B=np.zeros((len(i),m)); rr=np.arange(len(i));B[rr,i]=1.;B[rr,j]=-1.
        out.append((i,j,B,np.abs(B)))
    return tuple(out)

def locate_2d(reports, *, positions=None, shape=(4,4)):
    """Return a global antenna index in input order and relative drift hypotheses.

    reports: chronological Hermitian covariances or None; positions: integer
    [M,2] row/column coordinates matching input matrix order. If omitted, the
    declared rectangular shape is assumed to be in row-major order.
    Returns None if every report is missing. Unobservable phase is NaN.
    """
    available=[np.asarray(r) for r in reports if r is not None]
    if not available:return None
    if available[0].ndim!=2:raise ValueError("Expected square covariance matrices")
    m=available[0].shape[0]
    if any(r.shape!=(m,m) for r in available):raise ValueError("Inconsistent covariance shapes")
    coords=_validate_geometry(positions,m,shape)
    R=np.asarray(available,dtype=np.complex128)
    if not np.isfinite(R).all():raise ValueError("Nonfinite covariance")
    if not np.allclose(R,R.swapaxes(-1,-2).conj(),rtol=1e-6,atol=1e-9):
        raise ValueError("Non-Hermitian covariance")
    p=R.diagonal(axis1=-2,axis2=-1).real
    if np.any(p<=0):raise ValueError("Nonpositive covariance power")
    n=len(R);w=(1-ALPHA)**np.arange(n-1,-1,-1,dtype=float);w/=w.sum()
    db=10*np.log10(p);gain=(w@(db-db.mean(axis=1,keepdims=True)))*m/(m-1)
    num=np.zeros(m);info=np.zeros(m);visible=np.zeros(n,dtype=bool)
    root=np.sqrt(p)
    for i,j,B,B2 in _displacement_design(coords):
        c=R[:,i,j]/(root[:,i]*root[:,j])
        q=c.mean(axis=1);ok=np.abs(q)>=MIN_COHERENCE;visible|=ok
        y=np.angle(c*np.exp(-1j*np.angle(q[:,None])),deg=True)
        a=np.minimum(np.abs(c),1.)**2*ok[:,None]
        total=a.sum(axis=1);safe=np.where(total>0,total,1.)
        z=a@B;ay=a*y
        # Weighted projection sufficient statistics without an [n,pair,M] tensor.
        num+=w@(ay@B-z*(ay.sum(axis=1)/safe)[:,None])
        info+=w@(a@B2-z*z/safe[:,None])
    info=np.maximum(info,0.)  # roundoff only; weighted variance is nonnegative
    phase=np.divide(num,info,out=np.full(m,np.nan),where=info>1e-10)
    leverage=np.sqrt(info/max(float(info.max()),1e-10))
    score=np.hypot(gain/GAIN_UNIT_DB,np.nan_to_num(phase)*leverage/PHASE_UNIT_DEG)
    order=np.argsort(score)
    return dict(antenna=int(order[-1]),gain_db=gain,phase_deg=phase,distance=score,
                n_reports=n,phase_information=info,phase_reports=int(visible.sum()),
                score_margin=float(score[order[-1]]-score[order[-2]]),
                positions=np.array(coords))
