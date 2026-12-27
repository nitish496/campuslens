"""Review-only S1 hybrid server on a separate loopback port (leaves v1 untouched)."""
from pathlib import Path
import sys,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import rag
import server
from structured import Curriculum,answer
from http.server import ThreadingHTTPServer

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",choices=["qwen3:1.7b","phi3.5:3.8b-mini-instruct-q4_K_M"],required=True)
    args=p.parse_args()
    rag.MODEL=args.model;server.MODEL=args.model
    show=rag.request_json("/api/show",{"model":rag.MODEL})
    size=next((v for k,v in show.get("model_info",{}).items() if k.endswith(".parameter_count") and isinstance(v,(int,float))),None)
    assert size and size<4_000_000_000
    if "thinking" not in show.get("capabilities",[]):
        original=rag.request_json
        def compat(path,payload=None,timeout=120):
            if payload and path=="/api/chat" and payload.get("model")==rag.MODEL and payload.get("think") is False:
                payload={k:v for k,v in payload.items() if k!="think"}
            return original(path,payload,timeout=timeout)
        rag.request_json=compat
    curriculum=Curriculum.from_pdf()
    server.PORT=8767
    server.META.update(model=rag.MODEL,engine="structured",structured_courses=len(curriculum.courses),
      model_display="Phi-3.5 mini · 3.8B" if "phi" in rag.MODEL else "Qwen3 1.7B",
      model_license="MIT" if "phi" in rag.MODEL else "Apache 2.0")
    def ask(index,question,variant):
        if variant=="baseline":
            result=rag.answer_question(index,question,"baseline")
            result["route"]="original_rag"
            return result
        return answer(curriculum,index,question,"bm25")
    server.answer_question=ask
    print(f"CampusLens S1 review: http://{server.HOST}:{server.PORT} · {len(curriculum.courses)} parsed courses · local fallback {rag.MODEL}",flush=True)
    ThreadingHTTPServer((server.HOST,server.PORT),server.Handler).serve_forever()
if __name__=="__main__":main()
