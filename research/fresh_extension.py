# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Extend the completed original fresh run; never write its folder."""
import argparse, hashlib, json, os, platform, sys
from pathlib import Path
import numpy as np
import torch
from benchmark.observations import generate_batch
from benchmark.run_benchmark import sha, ESTIMATOR_SHA
from research.compare_published import NAMES, evaluate, atomic_json, read_batch, check_paired, export
from sionna.bench.mimo_ofdm_chest.persistence import sha256_fingerprint, write_json_atomic

def require(ok,message):
    if not ok:raise RuntimeError(message)

def reference_predictions(original,rows):
    keyed={(r["trajectory"],r["profile"],r["ebno_db"],r["window"]):(r["predicted"],r["correct"])
           for r in original if r["method"]=="locate_2d"}
    actual={(r["trajectory"],r["profile"],r["ebno_db"],r["window"]):(r["predicted"],r["correct"])
            for r in rows if r["method"]=="locate_2d"}
    require(keyed==actual,"LOCATE outputs do not reproduce the original exact observations")

def main():
    p=argparse.ArgumentParser();p.add_argument("--original-root",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--original-runner",type=Path,required=True)
    p.add_argument("--max-new-batches",type=int,default=63)
    p.add_argument("--allow-regenerated-paired",action="store_true",
        help="If covariance digests differ, rerun all methods on the same regenerated inputs and label differences.")
    a=p.parse_args()
    require(1<=a.max_new_batches<=63,"Batch limit")
    original=a.original_root.resolve();out=a.out.resolve()
    require(original!=out and original not in out.parents and out not in original.parents,"Output must be outside original run")
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location("original_confirmatory",a.original_runner);ref=module_from_spec(spec);spec.loader.exec_module(ref)
    plan=json.loads((original/"run_plan.json").read_text())
    require(sha(a.original_runner)==plan["runner_sha256"],"Original runner hash mismatch")
    require(ref.SEED==20261220 and plan["algorithm_sha256"]==ESTIMATOR_SHA,"Original plan mismatch")
    result=original/"outputs"/"sanad-locate-2d"/ref.SCENARIO
    marker=json.loads((result/"complete.json").read_text())
    require(marker["batch_count"]==63 and marker["run_id"]==sha256_fingerprint(plan),"Original 63-batch run is not complete")
    for file,digest in marker["files"].items():
        require(sha(result/file)==digest,"Original evidence integrity failure: "+file)
    require(torch.cuda.is_available(),"Same supported CUDA runtime required")
    torch.set_num_threads(2)
    require(all(os.environ.get(k)=="1" for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")),"BLAS threads must be one")
    cfg=ref.checked_config(original,"cuda:0")
    require(cfg.config_fingerprint()==plan["config_fingerprint"],"Original environment and configuration differ")
    h=ref.hardware("cuda:0")
    require({k:h[k] for k in ("gpu","gpu_capability","cuda","torch")}==plan["channel_device"] or a.allow_regenerated_paired,
            "Original GPU differs; use the same GPU, or explicitly opt in to a wholly paired regenerated comparison")
    extension_plan={"original_run_id":marker["run_id"],"original_complete_sha256":sha(result/"complete.json"),
        "methods":list(NAMES),"algorithm_sha256":ESTIMATOR_SHA,"comparison_code_sha256":sha(Path(__file__).with_name("compare_published.py")),
        "published_code_sha256":sha(Path(__file__).with_name("published_calibration.py")),"runner_sha256":sha(__file__),
        "seed":ref.SEED,"hardware":h,"allow_regenerated_paired":a.allow_regenerated_paired,
        "kind":"fresh-seed published-method comparison; new task, not an official leaderboard"}
    run_id=sha256_fingerprint(extension_plan)
    out.mkdir(parents=True,exist_ok=True)
    ep=out/"extension_plan.json"
    if ep.exists():require(json.loads(ep.read_text())==extension_plan,"Extension plan differs; do not mix hardware/versions/settings")
    else:write_json_atomic(ep,extension_plan)
    new=0;done=0
    for b in range(63):
        original_batch=ref.read_checkpoint(original,b,marker["run_id"],plan["methods"])
        dest=out/f"batch_{b:03}.json"
        old_digest=original_batch["covariance_sha256"]
        if dest.exists():
            r=read_batch(dest);require(r["run_id"]==run_id and r["original_covariance_sha256"]==old_digest,"Wrong checkpoint")
            check_paired(r["rows"],b);done+=1
            print(f"Verified extension {done}/63",flush=True);continue
        if new>=a.max_new_batches:continue
        cov,labels,missing,coords,no=generate_batch(cfg,b)
        digest=hashlib.sha256(cov.tobytes()).hexdigest()
        require(labels==original_batch["labels"] and missing.tolist()==original_batch["missing"] and
                coords.tolist()==original_batch["coordinates"] and np.allclose(no,original_batch["noise_variances"],rtol=1e-6),
                "Regenerated labels/mask/geometry/noise convention differ")
        match=digest==old_digest
        require(match or a.allow_regenerated_paired,
            f"Batch {b} covariance bytes differ. No original score reuse. Set explicit paired regeneration mode in a NEW extension output folder if needed.")
        rows,timing=evaluate(b,cov,labels,missing,coords)
        check_paired(rows,b)
        if match:reference_predictions(original_batch["rows"],rows)
        atomic_json(dest,dict(batch=b,kind="fresh",run_id=run_id,original_covariance_sha256=old_digest,
            covariance_sha256=digest,exact_original_covariance=match,rows=rows,timing=timing))
        done+=1;new+=1;print(f"Saved extension {done}/63; exact match={match}",flush=True)
        del cov,rows,timing
    if done<63:
        print(f"PARTIAL {done}/63 — resume using same extension folder",flush=True);return
    meta=export(out,list(range(63)))
    payloads=[read_batch(out/f"batch_{b:03}.json") for b in range(63)]
    meta.update(original_run_id=marker["run_id"],exact_batches=sum(r["exact_original_covariance"] for r in payloads),
                independent_trajectories_per_cell=252,original_scores_reused=False,
                estimates="All methods, including frozen LOCATE, were rerun on identical within-batch observations.",
                original_covariance_sha256={str(r["batch"]):r["original_covariance_sha256"] for r in payloads},
                latency="Total method-only time for all four windows per trajectory-condition; CPU same hardware group")
    write_json_atomic(out/"manifest.json",meta)
    files=["metrics.csv","summary.csv","primary_comparison.csv","per_antenna.csv","healthy_scores.csv","trials.csv","timing.csv","manifest.json","extension_plan.json"]
    write_json_atomic(out/"complete.json",dict(run_id=run_id,files={f:sha(out/f) for f in files},batch_count=63))
    print("COMPLETE",out,flush=True)

if __name__=="__main__":main()
