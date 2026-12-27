"""Post-baseline experiment: only Ollama model changes, original BM25 v1 frozen."""
from pathlib import Path
import csv,json,sys,hashlib,platform
from datetime import datetime,timezone
import psutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"eval"))
import rag
from run import load_questions,FIELDS

MODEL="phi3.5:3.8b-mini-instruct-q4_K_M"
BASELINE=ROOT/"eval/runs/20261227T122049Z"
QUESTIONS=BASELINE/"questions_frozen.csv"
EXPECTED_HASH="eb893ff68a22683087ca5f79e230f43f540b4ed490c77dac612d3ae943f3056d"
rag.MODEL=MODEL

def main():
    assert hashlib.sha256(QUESTIONS.read_bytes()).hexdigest()==EXPECTED_HASH
    questions=load_questions(QUESTIONS)
    tags=rag.request_json("/api/tags").get("models",[])
    entry=next((m for m in tags if m.get("name")==MODEL or m.get("model")==MODEL),None)
    assert entry is not None,"Model not installed"
    model_show=rag.request_json("/api/show",{"model":MODEL})
    info=model_show.get("model_info",{})
    size=next((value for key,value in info.items() if key.endswith(".parameter_count") and isinstance(value,(int,float))),None)
    if size is not None:assert size<4_000_000_000, size
    else:raise RuntimeError("Could not verify model parameter count in local metadata")
    cap=model_show.get("capabilities",[])
    if not isinstance(cap,list):cap=[]
    # Phi is not a thinking model. No reasoning mode is introduced.
    # Ollama may not accept the think option at all; omit only if capability absent.
    original=rag.request_json
    if "thinking" not in cap:
        def compat(path,payload=None,timeout=120):
            if payload is not None and path=="/api/chat" and payload.get("model")==MODEL and payload.get("think") is False:
                payload={k:v for k,v in payload.items() if k!="think"}
            return original(path,payload,timeout=timeout)
        rag.request_json=compat
    index=rag.Index.from_pdf()
    run_dir=ROOT/"eval/runs"/("model_only_phi_"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    run_dir.mkdir(exist_ok=False)
    (run_dir/"questions_frozen.csv").write_bytes(QUESTIONS.read_bytes())
    manifest={"experiment":"post-baseline model-only development experiment using same already-exposed 25 questions; not held-out generalization",
              "comparison_to":str(BASELINE.relative_to(ROOT))+" BM25 condition",
              "timestamp_utc":datetime.now(timezone.utc).isoformat(),"document_sha256":rag.document_hash(),
              "questions_sha256":EXPECTED_HASH,"rag_py_sha256":hashlib.sha256((ROOT/"rag.py").read_bytes()).hexdigest(),
              "model":MODEL,"model_digest":entry.get("digest"),"model_parameter_count":size,"model_details":entry.get("details"),
              "license":"MIT (official Microsoft model/Ollama registry)","capabilities":cap,
              "compatibility":"think:false omitted only for nonthinking Phi model; no reasoning mode introduced" if "thinking" not in cap else "same think:false",
              "hardware":platform.platform(),"machine":platform.machine(),"logical_cpus":psutil.cpu_count(),"system_ram_gib":round(psutil.virtual_memory().total/1024**3,2),
              "variant":"bm25_fixed","k":rag.TOP_K,
              "protocol":"Only model changed; same original retrieval, prompt, JSON schema, exact-quote validation, context, seed and chunking. Warm model; no other inference. This sequential model experiment is not interleaved with the earlier run."}
    (run_dir/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("RUN",run_dir,flush=True)
    print("Warming local Phi model, not scored",flush=True);rag.warmup()
    with (run_dir/"review.csv").open("w",newline="",encoding="utf-8") as f,(run_dir/"raw.jsonl").open("w",encoding="utf-8") as raw:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader()
        for n,row in enumerate(questions,1):
            out=dict(row,variant="bm25_phi")
            try:
                r=rag.answer_question(index,row["question"],"bm25")
                out.update({k:v for k,v in r.items() if k in FIELDS and k!="variant"})
                out["cited_pages"]="|".join(str(p) for p in sorted({s["page"] for s in r["sources"]}))
                out["cited_chunk_ids"]="|".join(s["id"] for s in r["sources"])
                out["retrieved_pages"]="|".join(str(p) for p in sorted({s["page"] for s in r["retrieved"]}))
                raw.write(json.dumps({"id":row["id"],**r,"variant":"bm25_phi"},ensure_ascii=False)+"\n")
            except Exception as exc:
                out["error"]=str(exc);raw.write(json.dumps({"id":row["id"],"variant":"bm25_phi","error":str(exc)})+"\n")
            writer.writerow(out);f.flush();raw.flush()
            print(f"{n}/25 {row['id']}: {out.get('reason','error')} {out.get('latency_seconds','')}s",flush=True)
    print("Completed 25 model-only requests; grade separately",run_dir,flush=True)

if __name__=="__main__":
    main()
