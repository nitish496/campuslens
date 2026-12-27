"""Preserve raw outputs; compute provisional scores from explicit reviewer judgments."""
from pathlib import Path
import argparse,csv,json,statistics,collections

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("run_dir",type=Path)
    ap.add_argument("judgments",type=Path,help="JSON: question ID -> [accuracy, hallucination, citation, explanation]; all answered rows required")
    args=ap.parse_args();p=args.run_dir
    rows=list(csv.DictReader((p/"review.csv").open(newline="",encoding="utf8")))
    raw=[json.loads(s) for s in (p/"raw.jsonl").read_text().splitlines()]
    J=json.loads(args.judgments.read_text())
    assert len(rows)==len(raw)==25 and len({r["id"] for r in rows})==25
    assert {r["id"] for r in rows if r["reason"]=="answered"}==set(J),"Explicit reviewer judgment required for every delivered answer"
    raw_by={r["id"]:r for r in raw}
    draft=[]
    for r in rows:
        rr=raw_by[r["id"]]
        if r["id"] in J:
            a,h,c,n=J[r["id"]]
            assert a in (0,1) and h in (0,1) and c in (0,1) and n
        else:
            absent=r["category"]=="absent";error=bool(r["error"])
            a,h,c=(1,0,1) if absent and not error else (0,0,0)
            reason=r["reason"]
            note={"scope_abstained":"No matching administrative data field exists in curriculum scope.",
                  "invalid_quote":"Exact-quote validator rejected model output; visible answer failed closed.",
                  "invalid_citation":"Returned source ID was invalid; visible answer failed closed.",
                  "model_abstained":"Local model declared insufficient evidence.",
                  "no_retrieval":"No retrieval query matches."}.get(reason,reason or "Runtime error")
            n=note+(" Correct abstention for absent ground truth." if a else " Accuracy failure; no unsupported factual answer delivered.")
        o=dict(r);o.update(correct_0_or_1=a,hallucinated_0_or_1=h,citation_correct_0_or_1=c,review_notes=n,
                reviewer_status="AI-assisted provisional reviewer judgment; candidate confirmation required",
                exact_evidence_quotes=" || ".join(f"PDF p{s['page']} [{s['id']}]: {s.get('quote','')}" for s in rr.get("sources",[])),
                retrieved_passages=" | ".join(f"p{x['page']}:{x['id']} ({x.get('score')})" for x in rr.get("retrieved",[])))
        draft.append(o)
    with (p/"review_draft.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(draft[0]));w.writeheader();w.writerows(draft)
    def n(key):return sum(int(x[key]) for x in draft)
    def mean(key,rows=draft):
        vals=[float(x[key]) for x in rows if x.get(key,"")!=""]
        return round(statistics.mean(vals),3) if vals else None
    counts=collections.Counter(r["reason"] or "runtime_error" for r in draft)
    route_counts=collections.Counter(r.get("route") or "model_only" for r in draft)
    answer_count=counts.get("answered",0)
    summary={"review_status":"AI-assisted provisional grades; candidate confirmation required","run_id":p.name,
     "n":25,"accuracy_correct":n("correct_0_or_1"),"accuracy_pct":4*n("correct_0_or_1"),
     "hallucinated_count":n("hallucinated_0_or_1"),"hallucinated_pct_all":4*n("hallucinated_0_or_1"),
     "hallucinated_pct_answered":round(100*n("hallucinated_0_or_1")/answer_count,2) if answer_count else None,
     "citation_correct_pct":4*n("citation_correct_0_or_1"),
     "mean_response_seconds":mean("latency_seconds"),"median_response_seconds":round(statistics.median(float(r["latency_seconds"]) for r in draft if r.get("latency_seconds")),3),
     "mean_loaded_model_mib":mean("model_memory_mib"),"mean_model_vram_mib":mean("model_vram_mib"),
     "mean_app_rss_mib":mean("app_rss_mib"),"visible_answered_count":answer_count,"runtime_error_count":sum(bool(r["error"]) for r in draft),
     "reason_counts":dict(counts),"route_counts":dict(route_counts),
     "mean_latency_by_route":{route:mean("latency_seconds",[r for r in draft if (r.get("route") or "model_only")==route]) for route in route_counts},
     "category_results":{c:{"correct":sum(int(r["correct_0_or_1"]) for r in draft if r["category"]==c),"n":sum(r["category"]==c for r in draft)} for c in ["easy","hard","absent"]}}
    (p/"draft_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
