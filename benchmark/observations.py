# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Use actual canonical Sionna Bench OFDM pilot observations on all 16 elements."""
import numpy as np
import torch
from sionna.phy.channel.tr38901 import AntennaArray
from sionna.phy.utils import ebnodb2no
from sionna.bench.mimo_ofdm_chest.benchmarking import build_resource_grid,build_channel_source,set_random_seed

def physical_coordinates(cfg):
    a=AntennaArray(num_rows=cfg.bs_num_rows,num_cols=cfg.bs_num_cols,
        polarization=cfg.bs_polarization,polarization_type=cfg.bs_polarization_type,
        antenna_pattern=cfg.bs_antenna_pattern,carrier_frequency=cfg.carrier_frequency,
        precision=cfg.precision,device=cfg.device)
    xyz=a.ant_pos.detach().cpu().numpy()
    zs=np.sort(np.unique(xyz[:,2]))[::-1];ys=np.sort(np.unique(xyz[:,1]))
    spacing=299792458/(2*cfg.carrier_frequency)
    if len(zs)!=4 or len(ys)!=4 or not np.allclose(np.diff(zs),-spacing,rtol=1e-4) or not np.allclose(np.diff(ys),spacing,rtol=1e-4):
        raise ValueError("Expected canonical 4x4 half-wave plane")
    p=np.c_[np.argmin(abs(xyz[:,2,None]-zs),axis=1),np.argmin(abs(xyz[:,1,None]-ys),axis=1)]
    if len(np.unique(p,axis=0))!=16:raise ValueError("Incomplete panel")
    return p

def pilot_grid(cfg,rg):
    pattern=rg.pilot_pattern;mask=pattern.mask.bool();pilots=pattern.pilots
    x=torch.zeros(mask.shape,dtype=pilots.dtype,device=pilots.device)
    for u in range(cfg.num_ue):
        for s in range(cfg.num_streams_per_tx):x[u,s][mask[u,s]]=pilots[u,s]
    f=x.reshape(cfg.num_ue*cfg.num_streams_per_tx,-1);active=(f.abs()>0).sum(0)
    if not torch.all((active==0)|(active==1)):raise ValueError("Expected orthogonal pilots")
    keep=active==1;symbol=f[:,keep].sum(0)
    if len(symbol)!=2*cfg.fft_size:raise ValueError("Unexpected pilot RE count")
    return x.unsqueeze(0).expand(cfg.batch_size,*x.shape).clone(),keep,symbol

def covariance_terms(X,P,Q):
    """Exact sufficient statistics for Y=D(X+sigma P)+sigma Q."""
    herm=lambda A:A+A.conj().T
    return (X@X.conj().T,herm(X@P.conj().T),P@P.conj().T,
            X@Q.conj().T,P@Q.conj().T,Q@Q.conj().T,X.shape[-1])

def drift_covariance(terms,no,d):
    A,B,C,E,F,G,n=terms;sig=np.sqrt(no*.5)
    base=A+sig*B+sig*sig*C;cross=sig*E+sig*sig*F
    left=d[:,None]*cross
    R=(d[:,None]*base*d[None,:].conj()+left+left.conj().T+sig*sig*G)/n
    return (R+R.conj().T)*.5

def generate_batch(cfg,b):
    p=cfg.drift_protocol;B=cfg.batch_size;T=p["reports"];M=16
    set_random_seed(cfg.evaluation_seed+b)
    rg=build_resource_grid(cfg);source=build_channel_source(cfg,rg);coords=physical_coordinates(cfg)
    x,keep,pilot=pilot_grid(cfg,rg);symbols=pilot.cpu().numpy()
    no=np.array([float(ebnodb2no(torch.tensor(e,dtype=torch.float32),cfg.num_bits_per_symbol,cfg.coderate,rg,
                precision=cfg.precision,device=cfg.device).cpu()) for e in p["ebno_dbs"]])
    rng=np.random.default_rng(np.random.SeedSequence([cfg.evaluation_seed,b,109]))
    ant=rng.integers(0,M,B);gain=rng.uniform(.3,.8,B)*rng.choice([-1,1],B)
    phase=rng.uniform(3,8,B)*rng.choice([-1,1],B);missing=rng.random((B,T))<p["missing_probability"]
    cov=np.empty((4,len(no),B,T,M,M),dtype=np.complex128)
    labels=[dict(antenna=int(ant[j]),gain_db=float(gain[j]),phase_deg=float(phase[j])) for j in range(B)]
    with torch.no_grad():
        for t in range(T):
            set_random_seed(cfg.evaluation_seed+b+t*cfg.num_mc_batches)
            source.sample(B);y,_=source(x,torch.tensor(0.,device=cfg.device))
            clean=(y[:,0].reshape(B,M,-1)[:,:,keep]/pilot[None,None,:]).cpu().numpy()
            f=min(1.,t/p["ramp_reports"])
            for j in range(B):
                if missing[j,t]:cov[:,:,j,t]=np.nan;continue
                rn=np.random.default_rng(np.random.SeedSequence([cfg.evaluation_seed,b,t,j,810]))
                z=lambda: (rn.standard_normal(clean[j].shape)+1j*rn.standard_normal(clean[j].shape))/np.sqrt(2)/symbols[None,:]
                terms=covariance_terms(clean[j].astype(complex),z(),z())
                D=np.ones((4,M),complex);D[0,ant[j]]=10**(f*gain[j]/20)*np.exp(1j*np.deg2rad(f*phase[j]))
                D[1,ant[j]]=10**(f*gain[j]/20);D[2,ant[j]]=np.exp(1j*np.deg2rad(f*phase[j]))
                for s,n in enumerate(no):
                    for k in range(4):cov[k,s,j,t]=drift_covariance(terms,n,D[k])
            if (t+1)%12==0:print(f"batch {b}: {t+1}/{T} reports",flush=True)
    return cov,labels,missing,coords,no
