#!/usr/bin/env python3
"""Active v27 on-demand resolver under CURRENT.yaml authority.

The authority selector is CURRENT.yaml, not the script filename or chat memory.
On unsafe selection use the integrity-verified synchronized full fallback.
No model agents, remote calls, or background processes are created here.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MANIFEST="v27/candidate/MODULE_MAP.json"

def digest(raw:bytes)->str:
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def normal(text:str)->str:
    folded=unicodedata.normalize("NFKD",text.casefold())
    stripped="".join(x for x in folded if not unicodedata.combining(x))
    return re.sub(r"\s+"," ",re.sub(r"[^a-z0-9]+"," ",stripped)).strip()

def has_term(haystack:str,term:str)->bool:
    needle=normal(term)
    return bool(needle) and bool(re.search(r"(?:^| )"+re.escape(needle)+r"(?: |$)",haystack))

def within_repo(path:str,root:Path=ROOT)->Path:
    if not isinstance(path,str) or not path.startswith("v27/candidate/"):
        raise ValueError("untrusted candidate path: "+repr(path))
    p=(root/path).resolve()
    if not p.is_relative_to(root.resolve()):
        raise ValueError("candidate path escapes repository")
    return p

def read_checked(path:str,seal:str,root:Path=ROOT)->str:
    if not re.fullmatch(r"[0-9a-f]{40}",seal or ""):
        raise ValueError("missing/invalid source Git blob pin for "+path)
    raw=within_repo(path,root).read_bytes()
    if digest(raw)!=seal: raise ValueError("source Git blob mismatch for "+path)
    return raw.decode("utf-8")

def git_sha(root:Path=ROOT)->str|None:
    result=subprocess.run(
        ["git","rev-parse","HEAD"],cwd=root,capture_output=True,text=True,
        check=False
    )
    sha=result.stdout.strip()
    return sha if result.returncode==0 and re.fullmatch(r"[0-9a-f]{40}",sha) else None

def route(task:str,context:str,manifest:dict)->tuple[list[str],list[str],list[str]]:
    desc=normal(task+" "+context)
    command_name=normal(task)
    routes=manifest.get("task_routes",[])
    # Public shortcut dispatch depends only on the actual user task, never on
    # incidental context. Select longest matching public command prefix.
    matched_public=[]
    for rule in routes:
        if rule.get("public_command") is True:
            aliases=([rule["command_trigger"]] if rule.get("command_trigger") else [])
            aliases+=rule.get("command_aliases",[])
            for alias in aliases:
                trigger=normal(alias)
                if trigger and (command_name==trigger or command_name.startswith(trigger+" ")):
                    matched_public.append((len(trigger),rule["id"]))
    if matched_public:
        longest=max(size for size,_ in matched_public)
        selected={rid for size,rid in matched_public if size==longest}
        if len(selected)!=1:
            raise ValueError("AMBIGUOUS_PUBLIC_COMMAND")
        routes=[r for r in routes if r["id"] in selected]
        desc=command_name
    else:
        # Generic topic lookup must NEVER load a public executable shortcut.
        # E.g. "Procedi con la roadmap" remains the contextual roadmap lane.
        routes=[r for r in routes if not r["id"].startswith("cmd_")]
    selected=[]
    goldens=[]
    labels=[]
    for rule in routes:
        if any(has_term(desc,term) for term in rule["terms"]):
            labels.append(rule["id"])
            selected.extend(rule["modules"])
            goldens.extend(rule.get("golden_ids",[]))
    ids={entry["id"] for entry in [*manifest["modules"],*manifest.get("policy_updates",[])]}
    # A continuation command must load the complete parallel-first/authorization
    # contract, not only the short Core summary. Bare "Procedi" with no task
    # context remains ambiguous and must use the verified full fallback.
    command=normal(task)
    continuation=any(has_term(command,word) for word in
                     ("procedi","continua","vai avanti","completa"))
    # A specific public command must retain one route and load its pinned
    # instruction even if a suffix says "completa"/"procedi". Generic
    # continuation enrichment is valid only without a public shortcut.
    if selected and continuation and not matched_public:
        selected.append("authority-execution")
        labels.append("continuation_authority")
    if any(name not in ids for name in selected):
        raise ValueError("route references missing module")
    ordered=[entry["id"] for entry in [*manifest["modules"],*manifest.get("policy_updates",[])] if entry["id"] in selected]
    return ordered,list(dict.fromkeys(goldens)),labels

def resolve(task:str,context:str="",expected_sha:str|None=None,
            load_text:bool=False,load_golden:bool=False,root:Path=ROOT)->dict:
    """Return data and selected docs, or fail closed to a pinned full fallback."""
    result={"candidate":"v27","active":False,"task":task,
            "selection":"", "note":"CURRENT.yaml remains authoritative."}
    current=(root/"CURRENT.yaml").read_text(encoding="utf-8")
    # Only CURRENT selects authority. Candidate may be evaluated in v26.8 mode;
    # a future v27 promotion must use the registered core, manifest, fallback.
    import yaml
    try:
        current_record=yaml.safe_load(current)
        if not isinstance(current_record,dict):
            raise ValueError("CURRENT is not a mapping")
        master=current_record["master"]
        current_version=str(master["version"])
        manifest=json.loads((root/MANIFEST).read_text(encoding="utf-8"))
        if current_version=="26.8":
            if manifest.get("status")!="CANDIDATE_NOT_ACTIVE":
                raise ValueError("candidate status disagrees with v26.8 CURRENT")
            result["active"]=False
            result["note"]="v27 shadow candidate; CURRENT v26.8 authoritative."
        elif current_version in ("27","27.0"):
            if manifest.get("status")!="ACTIVE":
                raise ValueError("v27 CURRENT requires ACTIVE module manifest")
            if master.get("path")!=manifest["core"]["path"]:
                raise ValueError("CURRENT master.path is not the pinned modular core")
            if master.get("versioned_path")!=manifest["living_fallback"]["path"]:
                raise ValueError("CURRENT versioned full fallback path mismatch")
            if master.get("modular_manifest")!=MANIFEST:
                raise ValueError("CURRENT module manifest path mismatch")
            if not manifest.get("living_fallback",{}).get("git_blob_sha"):
                raise ValueError("missing synchronized full fallback seal")
            result["active"]=True
            result["note"]="Active modular v27 resolved by CURRENT."
        else:
            return {**result,"selection":"BLOCKED",
                    "reason":"UNSUPPORTED_FACTORY_MASTER_VERSION"}
    except (KeyError,ValueError,TypeError,UnicodeError, OSError,
            yaml.YAMLError, json.JSONDecodeError) as exc:
        return {**result,"selection":"BLOCKED",
                "reason":"CURRENT_OR_MANIFEST_INVALID: "+str(exc)}
    sha=git_sha(root)
    if expected_sha is not None:
        if not re.fullmatch(r"[0-9a-f]{40}",expected_sha):
            return {**result,"selection":"BLOCKED","reason":"INVALID_EXPECTED_SHA"}
        if sha!=expected_sha:
            return {**result,"selection":"BLOCKED","reason":"FACTORY_SHA_MISMATCH_OR_UNAVAILABLE"}
    result["factory_sha"]=sha
    try:
        manifest=json.loads((root/MANIFEST).read_text(encoding="utf-8"))
        names,golden_ids,matched=route(task,context,manifest)
        # Classify explicit public commands BEFORE any integrity-checked read.
        # If Core or a module fails, we must fail closed instead of silently
        # invoking the generic full fallback for an executable shortcut.
        public_routes={r["id"] for r in manifest["task_routes"]
                       if r.get("public_command") is True}
        if not names: raise ValueError("NO_SAFE_MODULE_ROUTE")
        seals=manifest["integrity_blob_sha"]
        core=read_checked(manifest["core"]["path"],seals["core"],root)
        docs={manifest["core"]["path"]:core}
        for entry in [*manifest["modules"],*manifest.get("policy_updates",[])]:
            if entry["id"] in names:
                docs[entry["path"]]=read_checked(entry["path"],seals[entry["id"]],root)
        # Load exactly one SHA-pinned command contract for ANY public route,
        # including canonical legacy Audit/Capability/Mockup entrypoints.
        if len(matched)==1 and matched[0] in public_routes:
            reg=json.loads((root/"commands/REGISTRY.json").read_text(encoding="utf-8"))
            items=[x for x in reg.get("commands",[])
                   if x.get("route_id")==matched[0]
                   and (x.get("contract_version")==1
                        or x.get("legacy_contract_version")==1)]
            if len(items)!=1:
                raise ValueError("COMMAND_SPEC_REGISTRY_UNAVAILABLE")
            item=items[0]
            path=item.get("entrypoint","")
            allowed=("commands/specs/","audit/","capability/",
                     "v27/candidate/modules/")
            if not isinstance(path,str) or not path.startswith(allowed):
                raise ValueError("COMMAND_SPEC_UNSAFE_PATH")
            spec=(root/path).resolve()
            if not spec.is_relative_to(root.resolve()):
                raise ValueError("COMMAND_SPEC_UNSAFE_PATH")
            raw=spec.read_bytes()
            if (not re.fullmatch(r"[0-9a-f]{40}",item.get("spec_blob_sha",""))
                    or digest(raw)!=item["spec_blob_sha"]):
                raise ValueError("COMMAND_SPEC_INVALID_SEAL")
            docs[path]=raw.decode("utf-8")
        result.update(selection="MODULES",reason="ROUTE_MATCHED",route_rules=matched,
                      modules=names,document_paths=list(docs),
                      loaded_bytes=sum(len(s.encode("utf-8")) for s in docs.values()))
        if load_golden and golden_ids:
            # Registry path/status is authoritative; no need to load full Golden Index.
            import yaml
            registry=yaml.safe_load((root/"golden/GOLDEN_REGISTRY.yaml").read_text(encoding="utf-8"))
            if str(registry.get("master_version"))!=current_version:
                raise ValueError("Golden Registry baseline mismatch")
            registry_map={g["id"]:g for g in registry["goldens"]}
            chosen=[]
            for gid in golden_ids:
                golden=registry_map.get(gid)
                if not golden: raise ValueError("unknown Golden ID: "+gid)
                from golden_admission import check_admission, requires_review, reuse_scope
                level=check_admission(golden)
                if level=="DEPRECATED":
                    raise ValueError("deprecated Golden ID: "+gid)
                # Golden file content only materialized on explicit request.
                loc=(root/golden["path"]).resolve()
                if not loc.is_relative_to(root.resolve()) or not loc.is_file():
                    raise ValueError("unavailable Golden file: "+gid)
                needs_review=requires_review(golden)
                chosen.append({"id":gid,"path":golden["path"],
                               "status":golden["status"],
                               "admission_level":level,
                               "reuse_scope":reuse_scope(golden),
                               "freshness_status":golden.get("freshness_status"),
                               "provider_sensitive":golden.get("provider_sensitive",False),
                               "requires_review":needs_review})
                if load_text: docs[golden["path"]]=loc.read_text(encoding="utf-8")
            result["goldens"]=chosen
            if any(g["requires_review"] for g in chosen):
                result["golden_readiness"]="REVIEW_REQUIRED_NOT_CERTIFIED"
                result["golden_review_ids"]=[g["id"] for g in chosen
                                              if g["requires_review"]]
        if load_text:
            result["documents"]=docs
            result["loaded_bytes"]=sum(len(s.encode("utf-8")) for s in docs.values())
        return result
    except (KeyError,ValueError,OSError,UnicodeError,json.JSONDecodeError) as exc:
        cause=str(exc)
        if cause.startswith("COMMAND_SPEC_") or (len(locals().get("matched",[]))==1
                  and locals()["matched"][0] in locals().get("public_routes",set())):
            return {**result,"selection":"BLOCKED_COMMAND_SPEC_UNAVAILABLE","reason":cause}
        try:
            manifest=json.loads((root/MANIFEST).read_text(encoding="utf-8"))

            fb=manifest["living_fallback"]
            content=read_checked(fb["path"],fb["git_blob_sha"],root)
            # No old baseline silently used: only synchronized v27 artifact.
            result.update(selection="FALLBACK_BASELINE_USED",
                          reason=cause,
                          fallback_path=fb["path"],
                          fallback_git_blob_sha=fb["git_blob_sha"],
                          loaded_bytes=len(content.encode("utf-8")))
            if load_text:result["documents"]={fb["path"]:content}
            return result
        except (KeyError,ValueError,OSError,UnicodeError,json.JSONDecodeError) as second:
            return {**result,"selection":"BLOCKED_FACTORY_BASELINE_UNVERIFIED",
                    "reason":cause,"fallback_error":str(second)}

def main()->None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task",required=True)
    p.add_argument("--context",default="",help="Known task/roadmap scope. Required for bare 'Procedi' to route safely.")
    p.add_argument("--expected-sha",help="Optional pinned session SHA; reject mismatch or unavailable git SHA.")
    p.add_argument("--include-text",action="store_true",help="Include selected document contents in output")
    p.add_argument("--include-goldens",action="store_true",help="Resolve relevant Golden IDs against the Registry")
    args=p.parse_args()
    response=resolve(args.task,args.context,args.expected_sha,args.include_text,args.include_goldens)
    print(json.dumps(response,ensure_ascii=False,indent=2))
    if response["selection"] in ("BLOCKED","BLOCKED_FACTORY_BASELINE_UNVERIFIED","BLOCKED_COMMAND_SPEC_UNAVAILABLE"):
        raise SystemExit(2)

if __name__=="__main__":
    main()
