"""No guessed accuracy: summary requires human scores for all 50 rows."""
import argparse,csv,json,statistics
from collections import Counter
from pathlib import Path

def main():
    p=argparse.ArgumentParser(); p.add_argument("review",type=Path); a=p.parse_args()
    with a.review.open(newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    required=("correct_0_or_1","hallucinated_0_or_1","citation_correct_0_or_1")
    if len(rows)!=50 or len({(r["id"],r["variant"]) for r in rows})!=50:
        raise SystemExit("Need 50 unique question/variant results.")
    for r in rows:
        if any(r[k].strip() not in {"0","1"} for k in required):
            raise SystemExit(f"Grade all results first: missing 0/1 on {r['id']} {r['variant']}")
        if r["error"]:
            raise SystemExit(f"Rerun benchmark after resolving error: {r['id']} {r['variant']}")
    summary={}
    for variant in ("baseline","bm25"):
        group=[r for r in rows if r["variant"]==variant]
        if len(group)!=25: raise SystemExit(f"Missing rows: {variant}")
        def mean(field): return statistics.mean(float(r[field]) for r in group if r[field]) if any(r[field] for r in group) else None
        def pct(field): return round(100*mean(field),2)
        summary[variant]={"n":len(group),"accuracy_pct":pct(required[0]),"hallucination_pct":pct(required[1]),
          "citation_correct_pct":pct(required[2]),"mean_response_seconds":round(mean("latency_seconds"),3),
          "mean_loaded_model_mib":mean("model_memory_mib"),"mean_model_vram_mib":mean("model_vram_mib"),
          "mean_app_rss_mib":mean("app_rss_mib"),
          "abstentions":sum(r["reason"]!="answered" for r in group),"category_accuracy_pct":{
          category:round(100*statistics.mean(int(r[required[0]]) for r in group if r["category"]==category),2)
          for category in ("easy","hard","absent")}}
    (a.review.parent/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()
