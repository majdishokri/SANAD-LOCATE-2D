# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Paired evaluation of published URA adaptations. Never writes original run."""
import argparse, csv, hashlib, json, os, platform, time
from pathlib import Path
import numpy as np
from sanad_locate_2d import locate_2d
from benchmark.baselines import dense_planar_ls
from benchmark.config import PROFILES, WINDOWS
from benchmark.run_benchmark import ESTIMATOR_SHA, sha
from sanad_locate_2d import estimator
from research.published_calibration import METHODS, estimate_all_windows
NAMES=("locate_2d","dense_planar_ls",*METHODS)
SNRS=np.arange(-10.,15.01,2.5).tolist()
ALL_PROFILES=(*PROFILES,"healthy")

def eval_trajectory(reports,coords,name):
    if name=="locate_2d":return {w:locate_2d(reports[-w:],positions=coords) for w in WINDOWS}
    if name=="dense_planar_ls":return {w:dense_planar_ls(reports[-w:],coords) for w in WINDOWS}
    return estimate_all_windows(reports,coords,name,windows=WINDOWS)

def evaluate(b,cov,labels,missing,coords):
    if sha(estimator.__file__)!=ESTIMATOR_SHA:raise RuntimeError("Frozen LOCATE hash mismatch")
    if cov.shape!=(4,11,4,96,16,16) or len(np.unique(coords,axis=0))!=16:raise ValueError("Input shape/geometry")
    rows=[];timing=[]
    rng=np.random.default_rng(np.random.SeedSequence([b,181,820]))
    warm=[None if missing[0,t] else cov[3,0,0,t] for t in range(96)]
    for name in NAMES:eval_trajectory(warm,coords,name)
    for s,ebno in enumerate(SNRS):
        for j,y in enumerate(labels):
            for i,profile in enumerate(ALL_PROFILES):
                reports=[None if missing[j,t] else cov[i,s,j,t] for t in range(96)]
                for name in rng.permutation(NAMES):
                    start=time.perf_counter_ns();failure=None
                    try:
                        with np.errstate(invalid="raise",divide="raise",over="raise"):
                            result=eval_trajectory(reports,coords,name)
                    except (ValueError,np.linalg.LinAlgError,FloatingPointError) as e:
                        failure=type(e).__name__;result={w:None for w in WINDOWS}
                    elapsed=(time.perf_counter_ns()-start)*1e-6
                    timing.append(dict(batch=b,trajectory=j,profile=profile,ebno_db=ebno,method=str(name),all_windows_ms=elapsed,failure=failure))
                    for w,r in result.items():
                        true=None if profile=="healthy" else y["antenna"]
                        tg=None if true is None else 0. if profile=="phase_only" else y["gain_db"]
                        tp=None if true is None else 0. if profile=="gain_only" else y["phase_deg"]
                        pred=None if r is None else int(r["antenna"])
                        ge=pe=None
                        if r is not None and true is not None:
                            if np.isfinite(r["gain_db"][true]):ge=float(abs(r["gain_db"][true]-tg))
                            if np.isfinite(r["phase_deg"][true]):pe=float(abs((r["phase_deg"][true]-tp+180)%360-180))
                        rows.append(dict(batch=b,trajectory=j,sequence_id=b*4+j,profile=profile,ebno_db=ebno,
                          window=w,method=str(name),true_antenna=true,true_gain_db=tg,true_phase_deg=tp,
                          valid_reports=sum(r is not None for r in reports[-w:]),predicted=pred,
                          correct=None if true is None else pred==true,gain_error_db=ge,phase_error_deg=pe,
                          max_score=None if r is None else float(max(r["distance"])),
                          iterations=None if r is None else r.get("iterations"),converged=None if r is None else r.get("converged"),
                          failure=failure))
        print(f"batch {b} SNR {ebno:+g}: all methods done",flush=True)
    return rows,timing

def atomic_json(path,payload):
    from sionna.bench.mimo_ofdm_chest.persistence import write_json_atomic,sha256_fingerprint
    write_json_atomic(path,{"payload":payload,"sha256":sha256_fingerprint(payload)})

def read_batch(path):
    from sionna.bench.mimo_ofdm_chest.persistence import sha256_fingerprint
    x=json.loads(Path(path).read_text())
    if sha256_fingerprint(x["payload"])!=x["sha256"]:raise ValueError("Checkpoint digest failure")
    return x["payload"]

def run_development(cache,out,b):
    p=cache/f"batch_{b:03}.npz";m=json.loads(p.with_suffix(".json").read_text())
    if sha(p)!=m["sha256"]:raise ValueError("Corrupt development cache")
    with np.load(p,allow_pickle=False) as a:cov,missing,coords=[a[k] for k in ("cov","missing","coords")]
    digest=hashlib.sha256(cov.tobytes()).hexdigest()
    if digest!=m["covariance_sha256"]:raise ValueError("Input covariance mismatch")
    rows,timing=evaluate(b,cov,m["labels"],missing,coords)
    atomic_json(out/f"batch_{b:03}.json",dict(batch=b,kind="exploratory",covariance_sha256=digest,rows=rows,timing=timing))

def check_paired(rows,b):
    keys={(j,p,s,w,m) for j in range(4) for p in ALL_PROFILES for s in SNRS for w in WINDOWS for m in NAMES}
    found={(r["trajectory"],r["profile"],r["ebno_db"],r["window"],r["method"]) for r in rows if r["batch"]==b}
    if len(found)!=len(rows) or keys!=found:raise ValueError("Incomplete or duplicated paired trials")
def export(out,expected_batches):
    from collections import defaultdict
    paths=[out/f"batch_{b:03}.json" for b in expected_batches]
    payloads=[read_batch(p) for p in paths]
    for b,p in zip(expected_batches,payloads):check_paired(p["rows"],b)
    rows=[r for p in payloads for r in p["rows"]];timing=[r for p in payloads for r in p["timing"]]
    def csvout(name,data):
        with (out/name).open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    csvout("trials.csv",rows);csvout("timing.csv",timing)
    groups=defaultdict(list)
    for r in rows:
        if r["profile"]!="healthy":groups[r["method"],r["profile"],r["window"],r["ebno_db"]].append(r)
    mrows=[];boot=np.random.default_rng(73).integers(len(expected_batches),size=(1000,len(expected_batches)))
    for (name,profile,w,s),rs in sorted(groups.items()):
        ref={(r["batch"],r["trajectory"]):r["correct"] for r in groups["locate_2d",profile,w,s]}
        rates=np.array([np.mean([r["correct"] for r in rs if r["batch"]==b]) for b in expected_batches])
        delta=np.array([np.mean([int(r["correct"])-int(ref[b,r["trajectory"]]) for r in rs if r["batch"]==b]) for b in expected_batches])
        lo,hi=np.quantile(delta[boot].mean(1),[.025,.975])
        vals=lambda f:[r[f] for r in rs if r[f] is not None]
        mrows.append(dict(method=name,profile=profile,window=w,ebno_db=s,n=len(rs),correct=sum(r["correct"] for r in rs),
            accuracy=rates.mean(),delta_vs_locate=delta.mean(),delta_ci_low=lo,delta_ci_high=hi,
            gain_error_median_db=np.median(vals("gain_error_db")) if vals("gain_error_db") else None,
            phase_error_median_deg=np.median(vals("phase_error_deg")) if vals("phase_error_deg") else None,
            coverage=len(vals("predicted"))/len(rs),phase_coverage=len(vals("phase_error_deg"))/len(rs),
            convergence_fraction=np.mean(vals("converged")) if vals("converged") else None))
    csvout("metrics.csv",mrows)
    # Equal SNR weighting: independent unit remains the batch, not repeated conditions.
    summary=[]
    for name in NAMES:
        t=[r["all_windows_ms"] for r in timing if r["method"]==name]
        for profile in PROFILES:
            for w in WINDOWS:
                a=[r["accuracy"] for r in mrows if r["method"]==name and r["profile"]==profile and r["window"]==w]
                summary.append(dict(method=name,profile=profile,window=w,mean_top1=float(np.mean(a)),
                    median_all_four_windows_ms=float(np.median(t)),p95_all_four_windows_ms=float(np.percentile(t,95))))
    csvout("summary.csv",summary)
    # Confirmatory primary endpoint: equal SNR-average within each independent batch.
    prim=defaultdict(list)
    for r in rows:
        if r["profile"]=="joint" and r["window"]==96:prim[r["method"],r["batch"]].append(r["correct"])
    rate={name:np.array([np.mean(prim[name,b]) for b in expected_batches]) for name in NAMES}
    pr=[]
    for name in NAMES:
        a=rate[name];delta=a-rate["locate_2d"]
        lo,hi=np.quantile(a[boot].mean(1),[.025,.975]);dl,dh=np.quantile(delta[boot].mean(1),[.025,.975])
        pr.append(dict(method=name,mean_top1=a.mean(),ci_low=lo,ci_high=hi,
            delta_vs_locate=delta.mean(),delta_ci_low=dl,delta_ci_high=dh))
    csvout("primary_comparison.csv",pr)
    pe=[]
    for (name,p,w,s),rs in sorted(groups.items()):
        for ant in range(16):
            a=[r for r in rs if r["true_antenna"]==ant]
            if a:pe.append(dict(method=name,profile=p,window=w,ebno_db=s,antenna=ant,
                               count=len(a),correct=sum(r["correct"] for r in a),accuracy=np.mean([r["correct"] for r in a])))
    csvout("per_antenna.csv",pe)
    healthy=defaultdict(list)
    for r in rows:
        if r["profile"]=="healthy" and r["max_score"] is not None:
            healthy[r["method"],r["window"],r["ebno_db"]].append(r["max_score"])
    csvout("healthy_scores.csv",[dict(method=m,window=w,ebno_db=s,n=len(a),score_p99=np.percentile(a,99))
        for (m,w,s),a in sorted(healthy.items())])
    meta=dict(expected_batches=expected_batches,count=len(rows),methods=list(NAMES),kind=payloads[0]["kind"],
              covariance_sha256={str(p["batch"]):p["covariance_sha256"] for p in payloads})
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("SUMMARY",[(r["method"],r["profile"],round(100*r["mean_top1"],2),round(r["median_all_four_windows_ms"],2)) for r in summary if r["window"]==96])
    return meta

def main():
    p=argparse.ArgumentParser();p.add_argument("--development-cache",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--batch",type=int);p.add_argument("--export",action="store_true")
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.export:export(a.out,[0,1,2])
    else:run_development(a.development_cache,a.out,a.batch)
if __name__=="__main__":main()
