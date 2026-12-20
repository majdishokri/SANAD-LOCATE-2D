# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Original implementations of published calibration objectives, adapted to URA drift.

Liu et al., MNRAS 408 (2010), doi:10.1111/j.1365-2966.2010.17174.x,
sections 2.3-2.8: logcal and iterative lincal on redundant cross-correlations.
Weiss & Yeredor, IEEE TSP 68 (2020), doi:10.1109/TSP.2020.3014610,
eqs. 18-29: full-covariance plug-in OWLS, extended from ULA to planar lags.
Dillon et al., MNRAS 499 (2020), doi:10.1093/mnras/staa3001, sec. 2.2.3:
damped fixed-point redundant calibration (omnical).

Not the published authors' software or exact reproduction of their original
narrowband/statistical experiments. Per-report lag nuisance, temporal drift,
planar gauge, and single-element decision are task-specific adaptations.
"""
from functools import lru_cache
import numpy as np
from scipy.linalg import null_space, cho_factor, cho_solve

METHODS=("liu_logcal_ura","liu_lincal_ura","dillon_omnical_ura","weiss_yeredor_owls_ura")
WINDOWS=(12,24,48,96)
ALPHA=.05
def weights(n):
    w=(1-ALPHA)**np.arange(n-1,-1,-1,dtype=float)
    return w/w.sum()

@lru_cache(maxsize=16)
def design(coords):
    pos=np.asarray(coords);m=len(pos)
    qg=null_space(np.ones((1,m)));qp=null_space(np.c_[np.ones(m),pos].T)
    edges=[]
    for i in range(m):
        for j in range(i+1,m):
            d=pos[j]-pos[i]
            if d[0]<0 or (d[0]==0 and d[1]<0):a,b=j,i;d=-d
            else:a,b=i,j
            edges.append((a,b,tuple(d)))
    lags=sorted({d for _,_,d in edges});gidx={d:k for k,d in enumerate(lags)}
    i=np.array([a for a,_,_ in edges]);j=np.array([b for _,b,_ in edges]);k=np.array([gidx[d] for _,_,d in edges])
    G=np.eye(len(lags))[k]
    A=qg[i]+qg[j];B=qp[i]-qp[j]
    # Planar gauge removes overall gain, phase and both phase slopes.
    # Complex gain/phase derivatives for lincal.
    E=np.c_[A,1j*B]
    npar=A.shape[1]+B.shape[1];ng=len(lags);nu=1+2*ng
    # Full nonredundant Hermitian design for log covariance (OWLS).
    D=np.zeros((npar+nu,m,m),complex)
    v=np.c_[A,1j*B,np.zeros(len(i)),G,1j*G]
    D[:,i,j]=v.T;D[:,j,i]=v.T.conj()
    d=np.arange(m);D[:qg.shape[1],d,d]=(2*qg).T;D[npar,d,d]=1.
    return i,j,k,G,A,B,E,qg,qp,D

def _solve(H,b):
    H=(H+H.T)*.5
    try:return cho_solve(cho_factor(H,check_finite=False),b,check_finite=False)
    except np.linalg.LinAlgError:return np.linalg.pinv(H,rcond=1e-10)@b

def _group_phase(v,G,k):
    means=v@G
    return np.angle(v*np.exp(-1j*np.angle(means[:,k])))

def _window_data(reports,positions):
    r=np.asarray([r for r in reports if r is not None],complex)
    if not len(r):return None,None
    if r.ndim!=3 or not np.isfinite(r).all() or np.any(r.diagonal(axis1=1,axis2=2).real<=0):
        raise ValueError("Invalid covariance reports")
    return r/r.diagonal(axis1=1,axis2=2).real.mean(1)[:,None,None],design(tuple(map(tuple,positions)))

def _logcal(v,w,d):
    i,j,k,G,A,B,E,qg,qp,D=d
    # Liu logcal inverse-variance weights under equal visibility noise.
    a=np.abs(v)**2
    summ=a@G
    safe=np.maximum(summ,1e-30)
    y1=np.log(np.maximum(abs(v),1e-15))
    y2=_group_phase(v,G,k)
    out=[]
    for M,y in [(A,y1),(B,y2)]:
        # Exact weighted projection of one independent lag nuisance per report.
        # Total normal eq from all reports; vectorized group sufficient stats.
        total=w@a
        h=M.T@(total[:,None]*M)
        b=M.T@((w[:,None]*a*y).sum(0))
        for lag in range(G.shape[1]):
            ix=k==lag
            z=a[:,ix]@M[ix]
            h-=z.T@((w/safe[:,lag])[:,None]*z)
            b-=z.T@(w*(a[:,ix]*y[:,ix]).sum(1)/safe[:,lag])
        out.append(_solve(h,b))
    return np.r_[out[0],out[1]]

def _lincal(v,w,d,initial,max_iter=12,tol=1e-7):
    """Liu linearization with nuisance eliminated analytically each iteration."""
    i,j,k,G,A,B,E,qg,qp,D=d;n=qg.shape[1]
    def state(x):
        u=np.exp(A@x[:n]+1j*(B@x[n:]))
        den=G.T@abs(u)**2
        z=((v*u.conj())@G)/np.maximum(den,1e-30)
        rest=v-z[:,k]*u
        f=float(w@np.sum(abs(rest)**2,axis=1))
        return u,den,z,rest,f
    x=initial.copy()
    # Catastrophic bad logcal branch is avoidable by a data-only zero start.
    a=state(x)
    zero=np.zeros_like(x);b=state(zero)
    if not np.isfinite(a[-1]) or b[-1]<a[-1]:x=zero;a=b
    converged=False
    for it in range(max_iter):
        u,den,z,res,f=a
        du=u[:,None]*E
        # Schur projection of derivative out of per-report complex nuisance.
        j0=du-u[:,None]*((G.T@(u.conj()[:,None]*du))/den[:,None])[k]
        zl=z[:,k]
        h=(j0.conj().T@((w@abs(zl)**2)[:,None]*j0)).real
        b=(j0.conj().T@(w@(zl.conj()*res))).real
        dx=_solve(h,b)
        if np.max(abs(dx))<tol:converged=True;break
        accepted=False
        for scale in (1.,.5,.25,.125,.0625,.03125):
            candidate=x+scale*dx
            if np.max(abs(candidate))>8:continue
            new=state(candidate)
            if new[-1]<=f+1e-14:
                x=candidate;a=new;accepted=True;break
        if not accepted:break
        if abs(f-a[-1])<=tol*max(f,1e-12):converged=True;break
    return x,converged,it+1

def _omnical(v,w,d,initial,max_iter=100,tol=1e-7,damping=.4):
    """Dillon et al. (2020) damped coordinate fixed point, temporal URA adaptation."""
    i,j,k,G,A,B,E,qg,qp,D=d;n=qg.shape[1];m=len(qg)
    g=np.exp(qg@initial[:n]+1j*(qp@initial[n:]))
    def state(g):
        u=g[i]*g[j].conj()
        den=G.T@abs(u)**2
        z=((v*u.conj())@G)/np.maximum(den,1e-30)
        rest=v-z[:,k]*u
        return z,float(w@np.sum(abs(rest)**2,axis=1))
    z,f=state(g)
    if not np.isfinite(f) or state(np.ones(m,complex))[1]<f:
        g=np.ones(m,complex);z,f=state(g)
    conv=False
    for it in range(max_iter):
        zl=z[:,k]
        # Simultaneous conditional least-squares updates, with both orientations.
        a=w@(v*zl.conj());power=w@abs(zl)**2
        numerator=np.zeros(m,complex);denom=np.zeros(m)
        np.add.at(numerator,i,a*g[j]);np.add.at(numerator,j,a.conj()*g[i])
        np.add.at(denom,i,power*abs(g[j])**2);np.add.at(denom,j,power*abs(g[i])**2)
        proposal=numerator/np.maximum(denom,1e-30)
        new=(1-damping)*g+damping*proposal
        if np.any(abs(new)<1e-12):break
        # Restore relative gain/phase gauges after each update.
        new=np.exp(qg@(qg.T@np.log(abs(new)))+1j*(qp@(qp.T@np.angle(new))))
        znew,fnew=state(new)
        if not np.isfinite(fnew) or fnew>f+1e-12:break
        if np.linalg.norm(new-g)/np.linalg.norm(g)<tol:
            g=new;conv=True;break
        g=new;z=znew;f=fnew
    return np.r_[qg.T@np.log(abs(g)),qp.T@np.angle(g)],conv,it+1

def _hermitian_vectors(X,i,j):
    return np.concatenate([X.diagonal(axis1=-2,axis2=-1).real,
                           np.sqrt(2)*X[...,i,j].real,np.sqrt(2)*X[...,i,j].imag],axis=-1)

def _owls_stats(R,d):
    """Full Gaussian covariance weighting via equivalent Wishart metric.

    For δlog(R), δR ≈ R ⊙ δlog(R). In nonredundant Hermitian coordinates,
    GLS with the full covariance of the log error is equivalent to
    ||L^{-1} δR L^{-H}||_F², with LLᴴ=R (plug-in). This is eqs. 26-29
    in matrix form, including real/imag correlations. The common O(1/T)
    real-log bias is absorbed by each freely estimated lag intercept.
    """
    i,j,k,G,A,B,E,qg,qp,D=d;m=len(R);npar=E.shape[1]
    v=R[i,j]
    y=np.zeros_like(R)
    zr=np.log(np.maximum(abs(v),1e-15))+1j*_group_phase(v[None,:],G,k)[0]
    y[i,j]=zr;y[j,i]=zr.conj();y[np.diag_indices(m)]=np.log(R.diagonal().real)
    # Sample covariances should be positive definite with receiver noise.
    # A scale-relative floor only for numerical Cholesky stability.
    try:L=np.linalg.cholesky(R)
    except np.linalg.LinAlgError:L=np.linalg.cholesky(R+1e-8*np.eye(m)*R.trace().real/m)
    W=np.linalg.solve(L,np.eye(m))
    H=np.concatenate([D,y[None,:,:]],axis=0)*R[None,:,:]
    V=_hermitian_vectors(W@H@W.conj().T,i,j).T
    X=V[:,:npar];N=V[:,npar:-1];z=V[:,-1]
    # Schur complement eliminates all nuisance lags inside this report.
    NN=N.T@N;NX=N.T@X;Nz=N.T@z
    s=_solve(NN,np.c_[NX,Nz])
    H1=X.T@X-NX.T@s[:,:npar]
    b1=X.T@z-NX.T@s[:,-1]
    return (H1+H1.T)*.5,b1

def _decision(x,d,**extra):
    *_,qg,qp,D=d;n=qg.shape[1]
    Pg=np.sum(qg*qg,axis=1);Pp=np.sum(qp*qp,axis=1)
    # Same single-fault gauge correction and gain/phase units as dense LS.
    g=(20/np.log(10))*(qg@x[:n])/Pg
    p=np.rad2deg(qp@x[n:])/Pp
    score=np.hypot(g/.5,p/5.)
    if not np.isfinite(score).all():raise ValueError("Nonfinite calibration")
    return dict(antenna=int(np.argmax(score)),gain_db=g,phase_deg=p,distance=score,**extra)

def estimate_all_windows(reports,positions,method,windows=WINDOWS):
    """Return per-window results; reuse per-report OWLS stats across windows.

    Latency for this batch of windows should be measured end-to-end, not
    compared against single-window latency. Reports are chronological.
    """
    R,d=_window_data(reports,positions)
    if R is None:return {w:None for w in windows}
    i,j,k,G,A,B,E,qg,qp,D=d;v=R[:,i,j]
    if method=="weiss_yeredor_owls_ura":
        stats=[_owls_stats(r,d) for r in R]
        H=np.array([a for a,_ in stats]);b=np.array([b for _,b in stats])
    results={}
    for win in windows:
        n=sum(r is not None for r in reports[-win:])
        if not n:results[win]=None;continue
        w=weights(n)
        if method=="weiss_yeredor_owls_ura":
            x=_solve(np.einsum('t,tij->ij',w,H[-n:]),w@b[-n:])
            results[win]=_decision(x,d)
        elif method in ("liu_logcal_ura","liu_lincal_ura","dillon_omnical_ura"):
            x=_logcal(v[-n:],w,d)
            extra={}
            if method in ("liu_lincal_ura","dillon_omnical_ura"):
                solver=_lincal if method=="liu_lincal_ura" else _omnical
                x,conv,it=solver(v[-n:],w,d,x)
                extra=dict(converged=conv,iterations=it)
            results[win]=_decision(x,d,**extra)
        else:raise ValueError("Unknown method")
    return results
