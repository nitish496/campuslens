"""Paired benchmark; the candidate writes and grades the frozen question set."""
import argparse,csv,json,sys,time,platform,hashlib
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rag import Index, answer_question, document_hash, MODEL, warmup, ROOT, request_json
import psutil

INPUT=["id","category","question","expected_answer","expected_pages"]
FIELDS=INPUT+["variant","answer","cited_pages","cited_chunk_ids","retrieved_pages","reason","latency_seconds",
 "model_memory_mib","model_vram_mib","app_rss_mib","prompt_tokens","completion_tokens","error",
 "correct_0_or_1","hallucinated_0_or_1","citation_correct_0_or_1","review_notes"]

def load_questions(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=INPUT:
            raise ValueError("Keep the exact template columns: "+",".join(INPUT))
        rows=[{k:(r[k] or "").strip() for k in INPUT} for r in reader]
    if len(rows)!=25 or Counter(r["category"] for r in rows)!=Counter(easy=10,hard=10,absent=5):
        raise ValueError("Require exactly 10 easy, 10 hard and 5 absent questions")
    if len(set(r["id"] for r in rows))!=25 or any(not r["id"] or not r["question"] or not r["expected_answer"] for r in rows):
        raise ValueError("Fill every ID, question and expected answer; IDs must be unique")
    if len({r["question"].casefold() for r in rows}) != 25:
        raise ValueError("Questions must be unique")
    for r in rows:
        if r["category"]=="absent":
            if r["expected_pages"] or r["expected_answer"]!="NOT_FOUND":
                raise ValueError(f"{r['id']}: absent rows need NOT_FOUND and empty pages")
        elif not r["expected_pages"] or r["expected_answer"]=="NOT_FOUND":
            raise ValueError(f"{r['id']}: answerable rows need expected answer and PDF pages")
        else:
            try:
                pages=[int(p) for p in r["expected_pages"].split("|")]
                if any(p<1 or p>107 for p in pages):
                    raise ValueError()
            except ValueError:
                raise ValueError(f"{r['id']}: enter 1-based PDF pages separated by | (1–107)")
    return rows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--questions",type=Path,default=ROOT/"eval/questions.csv")
    args=ap.parse_args()
    rows=load_questions(args.questions)
    index=Index.from_pdf()
    run_dir=ROOT/"eval/runs"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir.mkdir(parents=True,exist_ok=False)
    frozen=args.questions.read_bytes()
    (run_dir/"questions_frozen.csv").write_bytes(frozen)
    tags=request_json("/api/tags").get("models",[])
    model_entry=next((m for m in tags if m.get("name")==MODEL or m.get("model")==MODEL),None)
    if model_entry is None:
        raise RuntimeError("Model not downloaded")
    manifest={"timestamp_utc":datetime.now(timezone.utc).isoformat(),"document_sha256":document_hash(),
              "questions_sha256":hashlib.sha256(frozen).hexdigest(),"model":MODEL,
              "model_digest":model_entry.get("digest"),"hardware":platform.platform(),
              "machine":platform.machine(),"logical_cpus":psutil.cpu_count(),
              "system_ram_gib":round(psutil.virtual_memory().total/1024**3,2),
              "variants":["baseline","bm25"],"k":6,
              "protocol":"Alternating A/B order per question; warm model, no history; same prompt/model/chunks/context/seed; only retrieval scoring differs"}
    (run_dir/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("Warming up local model (not scored).",flush=True); warmup()
    with (run_dir/"review.csv").open("w",newline="",encoding="utf-8") as f, (run_dir/"raw.jsonl").open("w",encoding="utf-8") as raw:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader()
        for n,row in enumerate(rows):
            variants=("baseline","bm25") if n%2==0 else ("bm25","baseline")
            for variant in variants:
                out=dict(row,variant=variant)
                try:
                    result=answer_question(index,row["question"],variant)
                    out.update({k:v for k,v in result.items() if k in FIELDS})
                    out["cited_pages"]="|".join(str(p) for p in sorted({s["page"] for s in result["sources"]}))
                    out["cited_chunk_ids"]="|".join(s["id"] for s in result["sources"])
                    out["retrieved_pages"]="|".join(str(p) for p in sorted({s["page"] for s in result["retrieved"]}))
                    raw.write(json.dumps({"id":row["id"],**result},ensure_ascii=False)+"\n")
                except Exception as exc:
                    out["error"]=str(exc); raw.write(json.dumps({"id":row["id"],"variant":variant,"error":str(exc)})+"\n")
                w.writerow(out); f.flush();raw.flush()
                print(f"{n+1}/25 {row['id']} {variant}: {out.get('reason','error')} {out.get('latency_seconds','')}s",flush=True)
    print("Review and grade all 50 rows here:",run_dir/"review.csv")

if __name__=="__main__":
    main()
