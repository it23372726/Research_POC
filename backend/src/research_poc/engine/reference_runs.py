"""Explicit local run management. Preserve immutable reference semantics."""
from dataclasses import asdict
from pathlib import Path
import re
import tempfile
from threading import Lock

from research_poc.engine.reference15 import Settings,SOURCE_SHA256
from research_poc.engine.primary4 import PrimarySettings
from research_poc.engine.primary_export import (CONFIG,PROFILES,VERSION,ENGINE_ID,root_for,read_manifest,
                                                  code_hash,build,load)
from research_poc.engine.parity_workspace import PINE_CONFIG
from research_poc.engine.artifacts import identities
from research_poc.engine.reference_visuals import build_index,get_index
from research_poc.market_data.checkpoint import atomic_json

RUN_LOCK=Lock()
ORIGINS=frozenset(f"http://{host}:{port}" for host in ("127.0.0.1","localhost") for port in (5173,8000))


def allowed_mutation(headers):
    return (headers.get("origin") in ORIGINS and headers.get("x-research-local")=="reference" and
            headers.get("content-type","").split(";",1)[0].strip().lower()=="application/json")


def config_for(profile):
    if profile=="pine_reference":
        return PINE_CONFIG
    if profile=="research_full_candidate":
        return CONFIG
    raise ValueError("unknown initialization profile")


def parse_build(payload):
    if not isinstance(payload,dict) or set(payload)!={"profile","settings","primary_settings"}:
        raise ValueError("invalid run request fields")
    profile=payload["profile"]
    config_for(profile)
    s,p=payload["settings"],payload["primary_settings"]
    if not isinstance(s,dict) or set(s)!=set(asdict(Settings(10))) or not isinstance(p,dict) or set(p)!=set(asdict(PrimarySettings())):
        raise ValueError("all original parameter fields required")
    settings,primary=Settings(**s),PrimarySettings(**p)
    if settings.tick_units>2**53-1:
        raise ValueError("tick exceeds exact client integer range")
    return profile,settings,primary


def compatible(view,key):
    if not isinstance(key,str) or not re.fullmatch(r"[0-9a-f]{64}",key):
        raise ValueError("invalid run fingerprint")
    directory=root_for(view)/key
    manifest=read_manifest(directory,key)
    ident=manifest["identity"]
    profile=ident["profile"]
    if (ident["engine_id"]!=ENGINE_ID or ident["code_sha256"]!=code_hash() or
        ident["source_sha256"]!=SOURCE_SHA256 or profile not in PROFILES or
        ident["start_ms"]!=PROFILES[profile] or ident["end_ms"]>view.store.cutoff or
        any(ident[k]!=v for k,v in identities(view).items())):
        raise ValueError("run incompatible with current reference/data")
    return directory,manifest


def summary(artifact):
    _,manifest=artifact
    i=manifest["identity"]
    return {"run_fingerprint":manifest["fingerprint"],"profile":i["profile"],"start_ms":i["start_ms"],
            "end_ms":i["end_ms"],"settings":i["settings"],"primary_settings":i["primary_settings"],
            "totals":i["totals"],"reference_parity_verified":False,"research_accepted":False}


def list_runs(view):
    root=root_for(view)
    out=[]
    skipped=0
    if root.exists():
        if root.resolve()!=root:
            raise ValueError("unsafe engine directory")
        for path in sorted(root.iterdir()):
            if not re.fullmatch(r"[0-9a-f]{64}",path.name):
                continue
            try:
                out.append(summary(compatible(view,path.name)))
            except (OSError,ValueError,KeyError,TypeError):
                skipped+=1
    selected={}
    for profile in PROFILES:
        try:
            artifact=load(view,config_for(profile))
            if artifact is not None and artifact[1]["identity"]["profile"]==profile:
                selected[profile]=artifact[1]["fingerprint"]
        except (OSError,ValueError,KeyError,TypeError):
            continue
    return {"runs":out,"selected":selected,"skipped":skipped,
            "defaults":{"settings":asdict(Settings(10)),"primary_settings":asdict(PrimarySettings())}}


def publish_selection(artifact):
    # All derived drawings are available before switching the run pointer.
    if get_index(artifact) is None:
        build_index(artifact)
    info=summary(artifact)
    atomic_json(config_for(info["profile"]),{"version":VERSION,"fingerprint":info["run_fingerprint"]})
    return info


def select_run(view,key):
    return publish_selection(compatible(view,key))


def build_run(view,payload):
    profile,settings,primary=parse_build(payload)
    # The existing build implementation writes a temporary selection. A
    # failure in either calculation or visual indexing never changes the
    # active pointer; completed immutable artifacts may still be retained.
    with tempfile.TemporaryDirectory(prefix="research-run-") as temp:
        pointer=Path(temp)/"selection.json"
        result=build(view,settings,profile,config=pointer,primary=primary)
        artifact=compatible(view,result["run_fingerprint"])
        return publish_selection(artifact)
