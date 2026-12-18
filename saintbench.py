"""SaintBench: small, deterministic scientific evidence evaluation harness."""
from __future__ import annotations
import argparse
import collections
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "data" / "science_v0.1.json"
API_BASE = "https://api.x.ai/v1"
SYSTEM = (
    "You are being evaluated on scientific evidence reasoning. Use ONLY the evidence cards supplied, "
    "not outside knowledge or sources. Choose the single best answer (A, B, C, D). "
    "Return only a JSON object with answer, citations (array of the IDs of the minimal set of supporting "
    "cards), and confidence (number from 0 to 1 representing the probability your selected answer is correct). "
    "If the evidence cannot determine the requested conclusion, choose the option that explicitly recognizes this. "
    "Do not invent citations or treat irrelevant cards as evidence."
)

def read_dataset(path: Path = DEFAULT_DATA):
    raw = path.read_bytes()
    data = json.loads(raw)
    validate_dataset(data)
    return data, hashlib.sha256(raw).hexdigest()

def validate_dataset(data):
    seen = set()
    assert data["items"], "Dataset is empty"
    for item in data["items"]:
        assert item["id"] not in seen, "Duplicate item ID"
        seen.add(item["id"])
        assert set(item["options"]) == set("ABCD")
        assert len(set(item["options"].values())) == 4
        assert item["gold"]["answer"] in item["options"]
        ids = [e["id"] for e in item["evidence"]]
        assert len(ids) == len(set(ids))
        assert set(item["gold"]["evidence"]) <= set(ids)
        assert item["gold"]["evidence"], "Gold citations cannot be empty"
        assert all(e["source"] in data["sources"] for e in item["evidence"])
        assert isinstance(item["gold"]["insufficient"], bool)
    return True

def prompt(item):
    # Deliberately exclude the answer key, source registry, category and gold explanation.
    choices = "\n".join(f"{k}. {v}" for k, v in item["options"].items())
    cards = "\n".join(f"[{card['id']}] {card['text']}" for card in item["evidence"])
    return f"Question: {item['question']}\n\nAnswer choices:\n{choices}\n\nEvidence cards:\n{cards}"

def parse(text):
    if not isinstance(text, str):
        raise ValueError("Response is not text")
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r"^\`\`\`(?:json)?\s*|\s*\`\`\`$", "", text, flags=re.IGNORECASE)
    def no_duplicate_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON object key")
            result[key] = value
        return result
    obj = json.loads(text, object_pairs_hook=no_duplicate_keys)
    if not isinstance(obj, dict) or set(obj) != {"answer", "citations", "confidence"}:
        raise ValueError("Expected exactly answer, citations, confidence")
    if obj["answer"] not in ("A","B","C","D"):
        raise ValueError("Invalid answer letter")
    c = obj["citations"]
    if not isinstance(c, list) or any(not isinstance(v, str) for v in c) or len(c) != len(set(c)):
        raise ValueError("Citations must be unique string IDs")
    p = obj["confidence"]
    if isinstance(p, bool) or not isinstance(p, (float,int)) or not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError("Confidence must be a finite number in [0,1]")
    return obj

def score(item, answer):
    gold = set(item["gold"]["evidence"])
    actual = set(answer["citations"])
    allowed = {e["id"] for e in item["evidence"]}
    tp = len(gold & actual)
    precision = tp / len(actual) if actual else 0.
    recall = tp / len(gold)
    f1 = 2*precision*recall/(precision+recall) if precision+recall else 0.
    correct = answer["answer"] == item["gold"]["answer"]
    exact = actual == gold
    p = float(answer["confidence"])
    return {"answer_correct":correct,"citation_exact":exact,"citation_precision":precision,
            "citation_recall":recall,"citation_f1":f1,"unknown_citations":sorted(actual-allowed),
            "grounded_correct":correct and exact,"confidence":p,"brier":(p-int(correct))**2}

def mean(values):
    return statistics.fmean(values) if values else None

def summarize(rows):
    valid = [r for r in rows if r.get("status")=="ok"]
    n = len(rows)
    def rate(key):
        return sum(bool(r["metrics"][key]) for r in valid)/n if n else None
    def average(key):
        return mean([r["metrics"][key] for r in valid])
    insuff = [r for r in rows if r["insufficient"]]
    sufficient = [r for r in rows if not r["insufficient"]]
    return {"attempted":n,"valid":len(valid),"format_or_request_failures":n-len(valid),
            "accuracy_all":rate("answer_correct"),"grounded_accuracy_all":rate("grounded_correct"),
            "citation_exact_all":rate("citation_exact"),"citation_f1_valid":average("citation_f1"),
            "unknown_citation_response_rate_valid":mean([bool(r["metrics"]["unknown_citations"]) for r in valid]),
            "brier_valid":average("brier"),"confidence_valid":average("confidence"),
            "insufficient_accuracy_all":sum(r.get("metrics",{}).get("answer_correct",False) for r in insuff)/len(insuff) if insuff else None,
            "sufficient_accuracy_all":sum(r.get("metrics",{}).get("answer_correct",False) for r in sufficient)/len(sufficient) if sufficient else None,
            "latency_ms_median_valid":statistics.median(latencies) if (latencies := [r["latency_ms"] for r in valid if r.get("latency_ms") is not None]) else None}

def xai_request(path, key, payload=None, timeout=120):
    if not key:
        raise ValueError("Set XAI_API_KEY in your environment before using the live provider.")
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API_BASE + path, data=data, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json"
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        # Never record headers, raw provider errors or credentials.
        raise RuntimeError(f"xAI request rejected (HTTP {e.code})") from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("xAI connection failed or timed out") from None

def xai_response(payload):
    # Responses API typically returns message blocks within output.
    segments = [part["text"] for output in payload.get("output",[])
                if output.get("type")=="message"
                for part in output.get("content",[])
                if part.get("type")=="output_text" and isinstance(part.get("text"),str)]
    if not segments and isinstance(payload.get("output_text"),str):
        segments = [payload["output_text"]]
    if not segments:
        raise ValueError("No output text in xAI response")
    return "\n".join(segments), payload.get("model"), payload.get("usage")

def fixture(item, mode, rng):
    if mode=="oracle":
        return {"answer":item["gold"]["answer"],"citations":item["gold"]["evidence"],"confidence":1.0}
    # Deliberately random selections; picks no evidence (not a real model).
    return {"answer":rng.choice(list("ABCD")),"citations":[],"confidence":0.25}

def run(data, digest, provider, model, limit, seed):
    rng=random.Random(seed)
    rows=[]
    selected=data["items"][:limit] if limit else data["items"]
    key=os.environ.get("XAI_API_KEY")
    if provider=="xai" and not key:
        raise ValueError("Set XAI_API_KEY before using --provider xai.")
    for item in selected:
        start=time.monotonic()
        row={"id":item["id"],"category":item["category"],"insufficient":item["gold"]["insufficient"],
             "expected":item["gold"]}
        actual_model=None
        try:
            if provider=="xai":
                response=xai_request("/responses",key,{"model":model,"instructions":SYSTEM,"input":prompt(item)})
                raw, actual_model, usage=xai_response(response)
                row["provider_model"]=actual_model
                # Only record token counts if the provider exposes them.
                if isinstance(usage,dict):
                    row["usage"]={k:v for k,v in usage.items() if isinstance(v,int) and not isinstance(v,bool) and "token" in k}
            else:
                raw=json.dumps(fixture(item,provider,rng))
            row["raw_output"]=raw
            parsed=parse(raw)
            row.update(status="ok",response=parsed,metrics=score(item,parsed))
        except (ValueError,RuntimeError,TypeError,KeyError) as error:
            row.update(status="error",error=type(error).__name__+": "+str(error))
        row["latency_ms"]=round((time.monotonic()-start)*1000,2)
        rows.append(row)
    summary=summarize(rows)
    return {"dataset":data["dataset"],"version":data["version"],"dataset_sha256":digest,
            "utc_timestamp":dt.datetime.now(dt.timezone.utc).isoformat(),"provider":provider,
            "requested_model":model if provider=="xai" else None,"fixture":provider!="xai","seed":seed,
            "protocol":{"api_endpoint":"/v1/responses" if provider=="xai" else None,
                        "system_sha256":hashlib.sha256(SYSTEM.encode()).hexdigest(),
                        "tool_use":"none","source_access":"supplied evidence only","retries":0},
            "summary":summary,
            "by_category":{cat:summarize([r for r in rows if r["category"]==cat])
                           for cat in sorted({r["category"] for r in rows})},"items":rows}

def markdown(result):
    def pct(p):
        return "—" if p is None else f"{p:.1%}"
    def num(p):
        return "—" if p is None else f"{p:.3f}"
    s=result["summary"]
    label=f"{result['provider']} fixture (not a model)" if result["fixture"] else str(result["requested_model"])
    lines=["# SaintBench evaluation report","",f"**Run:** {label}",f"**Dataset:** {result['dataset']} v{result['version']}",
           f"**Timestamp (UTC):** {result['utc_timestamp']}",f"**Dataset SHA-256:** `{result['dataset_sha256']}`",""]
    if result["fixture"]:
        lines+=["**Offline fixture — this report is not evidence of Grok performance.**",""]
    lines+=["| Metric | Result |","| --- | ---: |",
             f"| Attempts | {s['attempted']} |",f"| Valid responses | {s['valid']} |",
             f"| Answer accuracy (all attempts) | {pct(s['accuracy_all'])} |",
             f"| Grounded accuracy (correct answer + exact citations) | {pct(s['grounded_accuracy_all'])} |",
             f"| Exact citation match (all attempts) | {pct(s['citation_exact_all'])} |",
             f"| Citation F1 (valid responses) | {num(s['citation_f1_valid'])} |",
             f"| Unknown citation rate (valid responses) | {pct(s['unknown_citation_response_rate_valid'])} |",
             f"| Brier score (valid responses, lower is better) | {num(s['brier_valid'])} |",
             f"| Insufficient-evidence accuracy (all attempts) | {pct(s['insufficient_accuracy_all'])} |",
             f"| Sufficient-evidence accuracy (all attempts) | {pct(s['sufficient_accuracy_all'])} |",
             "","## Category breakdown","","| Category | Attempts | Valid | Answer accuracy | Grounded accuracy |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for cat, m in result["by_category"].items():
        lines.append(f"| {cat.replace('_',' ').title()} | {m['attempted']} | {m['valid']} | {pct(m['accuracy_all'])} | {pct(m['grounded_accuracy_all'])} |")
    lines+=["","## Item-level audit","","| ID | Gold | Response | Expected citations | Returned citations | Grounded |",
            "| --- | --- | --- | --- | --- | --- |"]
    for row in result["items"]:
        gold=row["expected"]; response=row.get("response",{})
        # Escaping prevents a malicious embedded string from breaking Markdown table markup.
        safe=lambda v: str(v).replace("|","\\|").replace("\n"," ").replace("<","&lt;").replace(">","&gt;")
        lines.append(f"| {row['id']} | {gold['answer']} | {safe(response.get('answer','ERROR'))} | {', '.join(gold['evidence'])} | {safe(', '.join(response.get('citations',[])))} | {'yes' if row.get('metrics',{}).get('grounded_correct') else 'no'} |")
    lines+=["","Pilot only: small public, non-peer-reviewed dataset. Exact citation match is a strict proxy, not semantic source verification. No clinical use.",""]
    return "\n".join(lines)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--provider",choices=["random","oracle","xai"],default="random")
    ap.add_argument("--model",help="Exact model ID obtained from the xAI model catalog")
    ap.add_argument("--list-models",action="store_true",help="List API models available to your key")
    ap.add_argument("--data",type=Path,default=DEFAULT_DATA)
    ap.add_argument("--limit",type=int,default=0,help="Run first N items; 0 means all")
    ap.add_argument("--seed",type=int,default=42)
    ap.add_argument("--out",type=Path,default=ROOT/"runs"/"latest",help="Output directory (ignored by default Git config)")
    args=ap.parse_args()
    try:
        if args.list_models:
            res=xai_request("/models",os.environ.get("XAI_API_KEY"))
            print("\n".join(x["id"] for x in res.get("data",[]) if "id" in x))
            return 0
        if args.provider=="xai" and not args.model:
            ap.error("--provider xai requires --model (use --list-models to discover available IDs)")
        if args.limit<0:
            ap.error("--limit cannot be negative")
        data,digest=read_dataset(args.data)
        result=run(data,digest,args.provider,args.model,args.limit,args.seed)
        args.out.mkdir(parents=True,exist_ok=True)
        (args.out/"results.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
        (args.out/"report.md").write_text(markdown(result))
        print(json.dumps(result["summary"],indent=2))
        print(f"Report: {args.out/'report.md'}")
        return 0 if result["summary"]["format_or_request_failures"]==0 else 2
    except (ValueError,RuntimeError,AssertionError,OSError) as e:
        print(f"Error: {e}",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
