"""Optional manual model observations; no network, billing or causal claims."""
from collections import defaultdict
from statistics import median
import re
import math

FIELDS = {"id","task_id","repo","source_sha","factory_sha","category","model","effort",
          "surface","outcome","reworks","elapsed_seconds","context_chars","quota",
          "evidence_url"}
CATEGORIES = {"ui","bugfix","feature","refactor","audit","content","release","other"}
OUTCOMES = {"PASS","FAIL","BLOCKED","NOT_VERIFIED"}
SHA = re.compile(r"[0-9a-f]{40}")
ID = re.compile(r"[A-Za-z0-9_.-]{1,100}")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
EVIDENCE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(?:pull/\d+|commit/[0-9a-f]{40}|actions/runs/\d+)(?:/)?")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def number(value):
    return type(value) in (int,float) and math.isfinite(value)

def validate(data):
    require(isinstance(data,dict) and set(data)=={"schema_version","records"}
            and type(data["schema_version"]) is int and data["schema_version"]==1
            and isinstance(data["records"],list), "invalid observation ledger")
    seen=set()
    pairs=set()
    for row in data["records"]:
        require(isinstance(row,dict) and set(row)==FIELDS,"invalid record fields")
        for key in ("id","task_id","model","effort","surface"):
            require(isinstance(row[key],str) and ID.fullmatch(row[key]),"invalid "+key)
        require(row["id"] not in seen,"duplicate observation id")
        seen.add(row["id"])
        require(isinstance(row["repo"],str) and REPO.fullmatch(row["repo"]),"invalid repo")
        for key in ("source_sha","factory_sha"):
            require(isinstance(row[key],str) and SHA.fullmatch(row[key]),"invalid "+key)
        require(row["category"] in CATEGORIES and row["outcome"] in OUTCOMES,"invalid category/outcome")
        require(row["surface"] in {"Chat","Work","Codex"},"invalid surface")
        require(type(row["reworks"]) is int and row["reworks"]>=0,"invalid reworks")
        for key in ("elapsed_seconds","context_chars"):
            val=row[key]
            require(val is None or (number(val) and val>=0 and
                    (key!="context_chars" or type(val) is int)),"invalid "+key)
        url=row["evidence_url"]
        require(isinstance(url,str) and EVIDENCE.fullmatch(url)
                and url.startswith("https://github.com/"+row["repo"]+"/"),"invalid evidence link")
        pair=tuple(row[k] for k in ("task_id","repo","source_sha","factory_sha","category","model","effort","surface"))
        require(pair not in pairs,"duplicate task configuration")
        pairs.add(pair)
        q=row["quota"]
        if q is not None:
            require(isinstance(q,dict) and set(q)=={"window","before_pct","after_pct","isolated","same_window"},
                    "invalid quota fields")
            require(q["window"] in {"weekly","5h","other"} and q["isolated"] is True
                    and q["same_window"] is True,"quota not comparable")
            b,a=q["before_pct"],q["after_pct"]
            require(number(b) and number(a) and 0<=b<=a<=100,"invalid used-quota percentages")
    return data["records"]

def summarize(data):
    rows=validate(data)
    groups=defaultdict(list)
    tasks=defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in ("model","effort","surface","category"))].append(row)
        tasks[tuple(row[k] for k in ("task_id","repo","source_sha","factory_sha","category","surface"))].append(row)
    result=[]
    for key,rs in sorted(groups.items()):
        passed=[r for r in rs if r["outcome"]=="PASS"]
        result.append(dict(zip(("model","effort","surface","category"),key)) | {
            "n":len(rs),"outcomes":{o:sum(r["outcome"]==o for r in rs) for o in sorted(OUTCOMES)},
            "first_pass_n":sum(r["reworks"]==0 for r in passed),
            "median_elapsed_seconds_pass":med([r["elapsed_seconds"] for r in passed if r["elapsed_seconds"] is not None]),
            "median_context_chars":med([r["context_chars"] for r in rs if r["context_chars"] is not None]),
            "quota_by_window":{w:{"n":len(qs),"median_used_percentage_points":med([q["after_pct"]-q["before_pct"] for q in qs])}
               for w in ("weekly","5h","other")
               for qs in [[r["quota"] for r in passed if r["quota"] is not None and r["quota"]["window"]==w]]}
        })
    comparisons=[]
    for key,rs in sorted(tasks.items()):
        if len(rs)<2: continue
        comparisons.append({"task_id":key[0],"repo":key[1],"source_sha":key[2],"factory_sha":key[3],
            "category":key[4],"surface":key[5],"observations":[
                {k:r[k] for k in ("id","model","effort","outcome","reworks","elapsed_seconds","quota","evidence_url")}
                for r in sorted(rs,key=lambda r:r["id"])]})
    return {"observations":len(rows),"groups":result,"matched_tasks":comparisons,
            "source":"MANUAL_REPORTED_METADATA","causal_attribution":"NOT_VERIFIED",
            "actual_billed_tokens":"NOT_MEASURED","quota_status":"OBSERVED_MANUAL_ONLY" if any(r["quota"] is not None for r in rows) else "NOT_MEASURED"}

def med(values):
    return median(values) if values else None
