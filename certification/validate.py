"""Compare library outputs without treating equivalent JSON numbers as different."""
import json
import math
import re
import hashlib
from collections import Counter
from pathlib import Path
import sys

def canonical(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Non-finite number")
        return int(value) if value.is_integer() else value
    if isinstance(value, list):
        return [canonical(v) for v in value]
    if isinstance(value, dict):
        return {k: canonical(v) for k,v in value.items()}
    return value

def key(name):
    return re.sub(r"[^a-z0-9]+", "_", re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()).strip("_")

def dump(x):
    return json.dumps(canonical(x), sort_keys=True, allow_nan=False)

def compare(a,b):
    if not a or not b:
        return {"status":"empty_or_missing"}
    if isinstance(a,list) and isinstance(b,list) and all(isinstance(r,dict) for r in a+b):
        def row(r):
            result={key(k):v for k,v in r.items()}
            if len(result)!=len(r):
                raise ValueError("Normalized field collision")
            return result
        a,b=list(map(row,a)),list(map(row,b))
        ca=set().union(*(r.keys() for r in a))
        cb=set().union(*(r.keys() for r in b))
        common=ca&cb
        def bag(rows):
            return Counter(dump({k:r[k] for k in common if k in r}) for r in rows)
        match=bool(common) and bag(a)==bag(b)
        return dict(status="common_fields_exact_match" if match else "review_required",python_rows=len(a),r_rows=len(b),common_columns=sorted(common),python_only=sorted(ca-cb),r_only=sorted(cb-ca))
    return {"status":"exact_match" if dump(a)==dump(b) else "review_required"}

def main(out):
    reports={lang:json.loads((out/f"full-{lang}-status.json").read_text()) for lang in ("python","r")}
    pairs={n:n for n in reports["python"] if n in reports["r"]}
    if "pga_player_odds" in reports["python"] and "pga_odds_player" in reports["r"]:
        pairs["pga_player_odds"]="pga_odds_player"
    results={}
    for p,r in pairs.items():
        paths=[out/f"full-python-{p}.json",out/f"full-r-{r}.json"]
        try:
            if any(reports[l][n]["status"]!="received" for l,n in (("python",p),("r",r))):
                results[p]={"status":"not_comparable","python_status":reports["python"][p]["status"],"r_status":reports["r"][r]["status"]}
            elif not all(x.exists() for x in paths):
                results[p]={"status":"missing_output"}
            else:
                results[p]=compare(*(json.loads(x.read_text()) for x in paths))
        except Exception as e:
            results[p]={"status":"review_required","error":str(e)}
    (out/"full-comparison.json").write_text(json.dumps(results,indent=2))
    inventory=[]
    for lang,report in reports.items():
        for name,rec in report.items():
            path=out/f"full-{lang}-{name}.json"
            # L1 only: receipt is not schema or semantic certification.
            inventory.append(dict(library=lang,function=name,level=1 if rec["status"]=="received" and path.exists() else 0,**rec,sha256=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None))
    (out/"certification-report.json").write_text(json.dumps(inventory,indent=2))
    return int(any(r["status"] in ("error","needs_fixture") for report in reports.values() for r in report.values()) or any(r["status"] in ("review_required","missing_output") for r in results.values()))

if __name__=="__main__":
    sys.exit(main(Path(sys.argv[1])))
