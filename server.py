"""Run with Python; static UI assets are local and no external services are used."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
from urllib.parse import urlsplit
from rag import Index, ROOT, PDF, MODEL, answer_question, document_hash, request_json
import os
from threading import Lock

HOST,PORT="127.0.0.1",8766
index=Index.from_pdf()
LOCK=Lock()
ASSETS={"/":("web/index.html","text/html; charset=utf-8"),
 "/style.css":("web/style.css","text/css; charset=utf-8"),
 "/app.js":("web/app.js","text/javascript; charset=utf-8"),
 "/curriculum.pdf":("data/curriculum.pdf","application/pdf")}
META={"model":MODEL,"pages":index.page_count,"chunks":len(index.chunks),"sha256":document_hash(),
      "source":"SVNIT Surat · B.Tech Artificial Intelligence · 2024–25",
      "source_url":"https://www.svnit.ac.in/web/department/ai/pdf/curriculum/B.%20Tech/BTech-AI-2024-25-Curriculum-First_to_Fouth_Year-Syllabus.pdf"}

class Handler(BaseHTTPRequestHandler):
    def send_standard_headers(self,mime,length,status=200):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(length))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header("Cache-Control","no-store")
        self.end_headers()

    def json(self,obj,status=200):
        body=json.dumps(obj,ensure_ascii=False).encode("utf-8")
        self.send_standard_headers("application/json; charset=utf-8",len(body),status)
        self.wfile.write(body)

    def safe_host(self):
        return self.headers.get("Host") in {f"{HOST}:{PORT}",f"localhost:{PORT}"}

    def do_GET(self):
        if not self.safe_host():
            return self.json({"error":"Host not allowed"},403)
        path=urlsplit(self.path).path
        if path == "/api/meta":
            return self.json(META)
        if path == "/api/health":
            try:
                models=request_json("/api/tags",timeout=4).get("models",[])
                ready=any(m.get("name")==MODEL or m.get("model")==MODEL for m in models)
                return self.json({"ready":ready,"model":MODEL})
            except RuntimeError:
                return self.json({"ready":False,"model":MODEL})
        if path not in ASSETS:
            return self.json({"error":"Not found"},404)
        name,mime=ASSETS[path]
        content=(ROOT/name).read_bytes()
        self.send_standard_headers(mime,len(content)); self.wfile.write(content)

    def do_POST(self):
        if not self.safe_host() or self.headers.get("Origin") not in {None,f"http://{HOST}:{PORT}",f"http://localhost:{PORT}"}:
            return self.json({"error":"Cross-origin requests rejected"},403)
        if self.path!="/api/ask":
            return self.json({"error":"Not found"},404)
        if not self.headers.get("Content-Type","").startswith("application/json"):
            return self.json({"error":"JSON request required"},415)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=8192:
                raise ValueError("Invalid request length")
            body=json.loads(self.rfile.read(length))
            if not isinstance(body,dict) or not isinstance(body.get("question"),str):
                raise ValueError("Question must be text")
            with LOCK:
                result=answer_question(index,body["question"],body.get("variant","bm25"))
            return self.json(result)
        except (ValueError,TypeError) as e:
            return self.json({"error":str(e)},400)
        except RuntimeError as e:
            return self.json({"error":str(e)},503)
        except Exception:
            return self.json({"error":"Unexpected local processing error"},500)

if __name__=="__main__":
    print(f"CampusLens: http://{HOST}:{PORT} · {index.page_count} PDF pages · {len(index.chunks)} passages",flush=True)
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
