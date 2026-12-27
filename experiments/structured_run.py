"""S1 post-baseline development comparison, no benchmark-question hardcoding."""
from pathlib import Path
import csv,json,sys,hashlib,platform,argparse
from datetime import datetime,timezone
import psutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/"eval"))
import rag
from run import load_questions,FIELDS
from structured import Curriculum,answer
BASELINE=ROOT/"eval/runs/20261227T122049Z"
QUESTIONS=BASELINE/"questions_frozen.csv"
EXPECTED_HASH="eb893ff68a22683087ca5f79e230f43f540b4ed490c77dac612d3ae943f3056d"

def main():
    p=argparse.ArgumentParser();p.add_argument("--model",choices=["qwen3:1.7b","phi3.5:3.8b-mini-instruct-q4_K_M"],required=True);p.add_argument("--comparison",required=True)
    args=p.parse_args();rag.MODEL=args.model
    assert hashlib.sha256(QUESTIONS.read_bytes()).hexdigest()==EXPECTED_HASH
    questions=load_questions(QUESTIONS)
    entry=next((m for m in rag.request_json("/api/tags").get("models",[]) if m.get("name")==rag.MODEL or m.get("model")==rag.MODEL),None)
    assert entry is not None,"Model not installed"
    show=rag.request_json("/api/show",{"model":rag.MODEL});cap=show.get("capabilities",[])
    size=next((v for k,v in show.get("model_info",{}).items() if k.endswith(".parameter_count") and isinstance(v,(int,float))),None)
    assert size and size<4_000_000_000
    original=rag.request_json
    if "thinking" not in cap:
        def compat(path,payload=None,timeout=120):
            if payload is not None and path=="/api/chat" and payload.get("model")==rag.MODEL and payload.get("think") is False:
                payload={k:v for k,v in payload.items() if k!="think"}
            return original(path,payload,timeout=timeout)
        rag.request_json=compat
    index=rag.Index.from_pdf();curriculum=Curriculum.from_pdf()
    run_dir=ROOT/"eval/runs"/("s1_structured_"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"));run_dir.mkdir(exist_ok=False)
    (run_dir/"questions_frozen.csv").write_bytes(QUESTIONS.read_bytes())
    manifest={"experiment":"S1 structured fact layer post-baseline iterative development experiment on same exposed question set; not held-out generalization",
     "comparison_to":args.comparison,"timestamp_utc":datetime.now(timezone.utc).isoformat(),
     "document_sha256":rag.document_hash(),"questions_sha256":EXPECTED_HASH,
     "rag_py_sha256":hashlib.sha256((ROOT/"rag.py").read_bytes()).hexdigest(),
     "structured_py_sha256":hashlib.sha256((ROOT/"experiments/structured.py").read_bytes()).hexdigest(),
     "model":rag.MODEL,"model_digest":entry.get("digest"),"model_parameter_count":size,"hardware":platform.platform(),"system_ram_gib":round(psutil.virtual_memory().total/1024**3,2),
     "schema_counts":{"detailed_courses":len(curriculum.courses),"overview_rows":len(curriculum.overview),"footnotes":len(curriculum.footnotes)},
     "variant":"bm25_structured","k":rag.TOP_K,
     "protocol":"Structural layer changes: layout-aware typed records + course continuation grouping; schema-grounded facts, deterministic arithmetic, exact source evidence and missing-administrative-field guard; original BM25+same local model fallback unchanged. This is a bundled structural architecture experiment, not an isolated ablation of each component. No benchmark question IDs or expected answers are used by the parser/router, and all original results retained."}
    (run_dir/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("RUN",run_dir,flush=True);print("Warming fallback model, not scored",flush=True);rag.warmup()
    fields=FIELDS+["route"]
    with (run_dir/"review.csv").open("w",newline="",encoding="utf-8") as f,(run_dir/"raw.jsonl").open("w",encoding="utf-8") as raw:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for n,row in enumerate(questions,1):
            out=dict(row,variant="bm25_structured")
            try:
                r=answer(curriculum,index,row["question"],"bm25")
                out.update({k:v for k,v in r.items() if k in fields and k!="variant"})
                out["cited_pages"]="|".join(str(p) for p in sorted({s["page"] for s in r["sources"]}))
                out["cited_chunk_ids"]="|".join(s["id"] for s in r["sources"])
                out["retrieved_pages"]="|".join(str(p) for p in sorted({s["page"] for s in r["retrieved"]}))
                raw.write(json.dumps({"id":row["id"],**r,"variant":"bm25_structured"},ensure_ascii=False)+"\n")
            except Exception as exc:
                out["error"]=str(exc);raw.write(json.dumps({"id":row["id"],"variant":"bm25_structured","error":str(exc)})+"\n")
            writer.writerow(out);f.flush();raw.flush()
            print(f"{n}/25 {row['id']}: {out.get('route','error')} {out.get('reason','error')} {out.get('latency_seconds','')}s",flush=True)
    print("Complete 25 structural-development requests; grade separately",run_dir,flush=True)
if __name__=="__main__":main()
