# SPDX-FileCopyrightText: 2026 Majdi Shokri
# SPDX-License-Identifier: Apache-2.0
"""Canonical upstream source configuration plus explicit new-task adaptations."""
from dataclasses import asdict, dataclass, replace
from importlib import metadata
from pathlib import Path
import hashlib
import platform
import sys
import sionna.bench.mimo_ofdm_chest as upstream
from sionna.bench.mimo_ofdm_chest.configs import SystemConfig, umi_3gpp_config
from sionna.bench.mimo_ofdm_chest.persistence import sha256_fingerprint
from packaging.version import Version

UPSTREAM_COMMIT = "9aa9d0c72871f97840295ebaba28c8822897bf7e"
REQUIRED = {"sionna": ">=2.1,<2.2", "torch": "2.11.0", "numpy": "2.4.4", "scipy": "1.17.1"}
# Verified exact upstream blob ids for key shared modules.
SOURCE_BLOBS = {
    "configs/system_config.py": "454617ec8c80236912b47d7141029e97ff7b09ed",
    "configs/umi_3gpp_config.py": "903b037f05183c3cadba3577828361a5ea0756cd",
    "benchmarking/result_store.py": "ed592163d649d653f37627c08aebd9e93e3f45ab",
    "asset_store.py": "aff1eaeafb959096f27ee285894f3409fbe7db88",
    "benchmarking/channel_source.py": "223623ff9d0bb078b7863edee8625b2d021a49a0",
    "benchmarking/communication_system.py": "4ee0cd3810c6ee589f416dde87d0979b96d54b8e",
    "benchmarking/channel_estimation.py": "df760e8247b5867e186ec5c44c7c77bb65b59cd2",
    "persistence.py": "884f8eb2e0aaa7bc72709e977cb087656474d3cc",
}
SCENARIO = "3gpp-umi-rf-drift-planar"
PROFILES = ("joint", "gain_only", "phase_only")
WINDOWS = (12,24,48,96)
SETTINGS = dict(alpha=.05,min_coherence=.10,gain_unit_db=.5,phase_unit_deg=5.)
def source_blobs():
    base=Path(upstream.__file__).parent
    out={}
    for name in SOURCE_BLOBS:
        b=(base/name).read_bytes()
        out[name]=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    return out

def validate_environment(development):
    actual={}
    for k in ("sionna-bench",*REQUIRED):
        try: actual[k]=metadata.version(k)
        except metadata.PackageNotFoundError: actual[k]=None
    problems=[]
    if sys.version_info[:2]!=(3,12): problems.append("Python 3.12 required")
    if actual["sionna-bench"]!="0.1.0":problems.append("Sionna Bench 0.1.0 required")
    v=actual["sionna"]
    if not v or not Version("2.1")<=Version(v)<Version("2.2"):problems.append("Sionna >=2.1,<2.2 required")
    for k in ("torch","numpy","scipy"):
        if not actual[k] or Version(actual[k]).base_version!=REQUIRED[k]:problems.append(k+" version mismatch")
    blobs=source_blobs()
    if blobs!=SOURCE_BLOBS:raise RuntimeError("Upstream source differs from reviewed commit")
    if problems and not development:raise RuntimeError("Canonical-aligned execution blocked: "+"; ".join(problems))
    return dict(python=platform.python_version(),packages=actual,upstream_commit=UPSTREAM_COMMIT,
                upstream_git_blobs=blobs,version_mismatches=problems,strict_environment_ok=not problems)

@dataclass(frozen=True)
class DriftConfig(SystemConfig):
    drift_protocol: dict
    def config_snapshot(self):
        x=super().config_snapshot()
        x["drift_protocol"]=self.drift_protocol
        x["config_fingerprint"]=sha256_fingerprint({k:v for k,v in x.items() if k not in ("runtime","config_fingerprint")})
        return x

def make_config(*,development_batches,device,output_dir,batch_start=0):
    base=replace(umi_3gpp_config,scenario_id=SCENARIO,device=device,output_dir=str(output_dir))
    development=development_batches is not None
    count=int(development_batches) if development else base.num_mc_batches
    if count<1 or batch_start<0 or batch_start+count>base.num_mc_batches or (not development and batch_start!=0):
        raise ValueError("Invalid canonical batch subset")
    provenance=validate_environment(development)
    protocol=dict(task="conditional single-element relative drift localization over all 16 elements",
        development=development,official_nvidia_benchmark=False,upstream_environment=provenance,
        source_config=umi_3gpp_config.config_snapshot(),reports=96,ramp_reports=80,window_reports=list(WINDOWS),
        ebno_dbs=base.snr_db_range(),actual_batch_indices=list(range(batch_start,batch_start+count)),
        profiles=list(PROFILES),fault_gain_range_db=[.3,.8],fault_phase_range_deg=[3.,8.],
        missing_probability=.05,post_noise_fraction=.5,
        gain_phase_truth="terminal plateau; independent signed deviations; one faulty element globally",
        calibration_settings=SETTINGS,bootstrap_replicates=1000,bootstrap_seed=73,
        report_seed_rule="evaluation_seed + batch_index + report_index * canonical_num_mc_batches",
        source="upstream build_resource_grid and build_channel_source; all active pilot REs; no data REs or decoder",
        clustering="one batch cluster; paired profiles and Eb/N0s",
        tuning="none; fixed v0.1.0",
        comparison="2D shared-input global localization; optional external frozen V2 row-scan")
    return DriftConfig(**asdict(base),drift_protocol=protocol)
