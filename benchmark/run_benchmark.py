# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Full-panel RF drift evaluation. This is not the existing channel-estimation task."""
import argparse,csv,hashlib,json,platform,time,os
from pathlib import Path
import numpy as np
from sionna.bench.mimo_ofdm_chest.persistence import sha256_fingerprint,write_json_atomic,write_npz_atomic
from sionna.bench.mimo_ofdm_chest.benchmarking.result_store import prepare_paper_result_dir,record_result
from .config import make_config
from .observations import generate_batch
from .baselines import methods
from sanad_locate_2d import estimator

SLUG="sanad-locate-2d"
ESTIMATOR_SHA="96e98b92b036d8fc83913381d6cd9bf698eea163ead868670fdb58d1c3a44ed3"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def config_for_data(cfg):
    # Actual batch subset, estimator inclusion and output destination do not
    # affect observations. Retain all structural/seed/version settings.
    x=cfg.config_snapshot();x.pop("runtime");x.pop("config_fingerprint")
    p=x["drift_protocol"]=dict(x["drift_protocol"])
    for k in ("actual_batch_indices","comparison"):
        p.pop(k,None)
    return sha256_fingerprint(x)

def cached_batch(cfg,b,cache):
    cache.mkdir(parents=True,exist_ok=True)
    path=cache/f"batch_{b:03}.npz";meta=path.with_suffix(".json")
    fp=config_for_data(cfg)
    if path.exists() or meta.exists():
        m=json.loads(meta.read_text())
        if m["data_fingerprint"]!=fp or m["sha256"]!=sha(path):raise RuntimeError("Incompatible cached input")
        with np.load(path,allow_pickle=False) as z:
            cov,missing,coords,no=[z[k] for k in ("cov","missing","coords","no")]
        labels=m["labels"]
    else:
        cov,labels,missing,coords,no=generate_batch(cfg,b)
        write_npz_atomic(path,cov=cov,missing=missing,coords=coords,no=no)
        m=dict(batch=b,data_fingerprint=fp,sha256=sha(path),covariance_sha256=hashlib.sha256(cov.tobytes()).hexdigest(),
               labels=labels,coordinates=coords.tolist(),noise_variances=no.tolist())
        write_json_atomic(meta,m)
    if cov.shape!=(4,len(cfg.drift_protocol["ebno_dbs"]),cfg.batch_size,96,16,16):
        raise ValueError("Unexpected covariance dimensions")
    if hashlib.sha256(cov.tobytes()).hexdigest()!=m["covariance_sha256"]:raise RuntimeError("Covariance integrity failure")
    return cov,labels,missing,coords,no,m

def score(reports,m,coords,truth):
    start=time.perf_counter_ns();r=None
    try:
        with np.errstate(invalid="raise",divide="raise",over="raise"):r=m(reports,coords)
        if r is not None and (not np.isfinite(r["gain_db"]).all() or not np.isfinite(r["distance"]).all()):r=None
    except (ValueError,FloatingPointError,np.linalg.LinAlgError):r=None
    ms=(time.perf_counter_ns()-start)*1e-6
    pred=None if r is None else int(r["antenna"]);g=p=None
    if truth is not None and r is not None:
        k=truth["antenna"];g=float(abs(r["gain_db"][k]-truth["gain_db"]))
        if np.isfinite(r["phase_deg"][k]):p=float(abs((r["phase_deg"][k]-truth["phase_deg"]+180)%360-180))
    return dict(predicted=pred,correct=None if truth is None else pred==truth["antenna"],
        gain_error_db=g,phase_error_deg=p,ms=ms,max_score=None if r is None else float(max(r["distance"])))

def evaluate_batch(cfg,b,cov,labels,missing,coords,method_map):
    rows=[];p=cfg.drift_protocol;rng=np.random.default_rng(np.random.SeedSequence([cfg.evaluation_seed,b,71]))
    names=list(method_map)
    # Warm each method on one admissible common input before timing.
    good=np.flatnonzero(~missing[0]);warm=list(cov[3,0,0,good[-min(12,len(good)):]])
    if warm:
        for m in method_map.values():m(warm,coords)
    for s,ebno in enumerate(p["ebno_dbs"]):
        for j,y in enumerate(labels):
            for w in p["window_reports"]:
                for i,profile in enumerate([*p["profiles"],"healthy"]):
                    truth=None if profile=="healthy" else dict(y)
                    if profile=="gain_only":truth["phase_deg"]=0.
                    if profile=="phase_only":truth["gain_db"]=0.
                    rs=[None if missing[j,t] else cov[i,s,j,t] for t in range(96-w,96)]
                    for name in rng.permutation(names):
                        rows.append(dict(batch=b,trajectory=j,sequence_id=b*cfg.batch_size+j,profile=profile,
                          ebno_db=ebno,window=w,method=str(name),true_antenna=None if truth is None else truth["antenna"],
                          true_gain_db=None if truth is None else truth["gain_db"],true_phase_deg=None if truth is None else truth["phase_deg"],
                          valid_reports=sum(x is not None for x in rs),**score(rs,method_map[name],coords,truth)))
    return rows

def aggregate(cfg,rows,name):
    p=cfg.drift_protocol;profiles=p["profiles"];windows=p["window_reports"];snrs=p["ebno_dbs"];batches=p["actual_batch_indices"]
    fields=("top1_accuracy","top1_lower_confidence_interval","top1_upper_confidence_interval","paired_delta_vs_dense",
            "paired_delta_lower_confidence_interval","paired_delta_upper_confidence_interval","gain_error_median_db","phase_error_median_deg",
            "prediction_coverage","phase_coverage","latency_median_ms","latency_p95_ms","healthy_score_p99","n_fault","n_correct")
    out={k:np.full((len(profiles),len(windows),len(snrs)),np.nan) for k in fields}
    groups={};med=lambda x:float(np.median(x)) if x else np.nan
    for r in rows:groups.setdefault((r["method"],r["profile"],r["window"],r["ebno_db"]),[]).append(r)
    idx=np.random.default_rng(p["bootstrap_seed"]).integers(len(batches),size=(p["bootstrap_replicates"],len(batches)))
    for i,profile in enumerate(profiles):
        for j,w in enumerate(windows):
            for k,s in enumerate(snrs):
                a=groups[name,profile,w,s];h=groups[name,"healthy",w,s];ref={r["sequence_id"]:r for r in groups["dense_planar_ls",profile,w,s]}
                ix=(i,j,k);n=len(a);assert n==len(batches)*cfg.batch_size
                rates=np.array([np.mean([r["correct"] for r in a if r["batch"]==b]) for b in batches])
                delta=np.array([np.mean([int(r["correct"])-int(ref[r["sequence_id"]]["correct"]) for r in a if r["batch"]==b]) for b in batches])
                out["n_fault"][ix]=n;out["n_correct"][ix]=sum(r["correct"] for r in a)
                out["top1_accuracy"][ix]=rates.mean();out["paired_delta_vs_dense"][ix]=delta.mean()
                if len(batches)>1:
                    for prefix,v in (("top1",rates),("paired_delta",delta)):
                        lo,hi=np.quantile(v[idx].mean(axis=1),[.025,.975]);out[prefix+"_lower_confidence_interval"][ix]=lo;out[prefix+"_upper_confidence_interval"][ix]=hi
                for f in ("gain_error_db","phase_error_deg"):
                    out[f.replace("_db","_median_db").replace("_deg","_median_deg")][ix]=med([r[f] for r in a if r[f] is not None])
                out["prediction_coverage"][ix]=np.mean([r["predicted"] is not None for r in a]);out["phase_coverage"][ix]=np.mean([r["phase_error_deg"] is not None for r in a])
                out["latency_median_ms"][ix]=med([r["ms"] for r in a]);out["latency_p95_ms"][ix]=np.percentile([r["ms"] for r in a],95)
                hs=[r["max_score"] for r in h if r["max_score"] is not None]
                out["healthy_score_p99"][ix]=np.percentile(hs,99) if hs else np.nan
    return dict(profiles=np.asarray(profiles),window_reports=np.asarray(windows),ebno_dbs=np.asarray(snrs),**out)

def run_benchmark(cfg,*,cache_dir,v2_path=None,generate_only=False):
    if sha(estimator.__file__)!=ESTIMATOR_SHA:raise RuntimeError("Estimator is not frozen v0.1.0")
    rows=[];manifest=[];mm=methods(v2_path)
    # Method choices are persisted separately, not mixed with data-generating settings.
    for b in cfg.drift_protocol["actual_batch_indices"]:
        cov,labels,missing,coords,no,m=cached_batch(cfg,b,cache_dir);manifest.append(m)
        if not generate_only:rows.extend(evaluate_batch(cfg,b,cov,labels,missing,coords,mm))
        print(f"completed batch {b}",flush=True)
    if generate_only:return
    root=Path(prepare_paper_result_dir(cfg,SLUG,smoke=cfg.drift_protocol["development"]))
    if (root/"results.json").exists():raise FileExistsError("Use a fresh result directory")
    with (root/"trials.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    write_json_atomic(root/"observation_manifest.json",dict(batches=manifest,config_fingerprint=cfg.config_fingerprint()))
    write_json_atomic(root/"method_manifest.json",dict(algorithm_sha256=ESTIMATOR_SHA,methods=list(mm),v2_external=bool(v2_path),
        python=platform.python_version(),cpu=next((l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),platform.machine()),threads={k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}))
    for name in mm:
        a=aggregate(cfg,rows,name);write_npz_atomic(root/(name+".npz"),**a)
        record_result(cfg,SLUG,type(mm[name]),result_name=name,constructor_arguments={},smoke=cfg.drift_protocol["development"])
    print(root,flush=True)
    return root

def main():
    import torch
    p=argparse.ArgumentParser();p.add_argument("--output-dir",type=Path,required=True);p.add_argument("--cache-dir",type=Path,required=True)
    p.add_argument("--device",default="cpu");p.add_argument("--development-batches",type=int);p.add_argument("--batch-start",type=int,default=0)
    p.add_argument("--v2-path",type=Path);p.add_argument("--generate-only",action="store_true");p.add_argument("--torch-threads",type=int,default=2)
    a=p.parse_args();torch.set_num_threads(a.torch_threads)
    cfg=make_config(development_batches=a.development_batches,batch_start=a.batch_start,device=a.device,output_dir=a.output_dir)
    run_benchmark(cfg,cache_dir=a.cache_dir,v2_path=a.v2_path,generate_only=a.generate_only)
if __name__=="__main__":main()
