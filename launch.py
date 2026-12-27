"""CampusLens: the approved local UI, frozen RAG core, and on-device PDF previews."""
import re
import shutil
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from http.server import ThreadingHTTPServer

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"experiments"))
import rag, server
from structured import Curriculum, answer

rag.MODEL=server.MODEL="qwen3:1.7b"
curriculum=Curriculum.from_pdf()
server.PORT=8780
server.META.update(model=rag.MODEL,engine="structured",structured_courses=len(curriculum.courses),
                   model_display="Qwen3 1.7B",model_license="Apache 2.0")
def ask(index, question, variant):
    if variant=="baseline":
        result=rag.answer_question(index,question,"baseline")
        result["route"]="original_rag"
        return result
    return answer(curriculum,index,question,"bm25")
server.answer_question=ask

PAGE_LOCK=threading.Lock()
ASSETS={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css"),
        "/app.js":("app.js","text/javascript"),"/folio.js":("folio.js","text/javascript"),
        "/reading-room-original.jpg":("reading-room-original.jpg","image/jpeg")}
class CampusLens(server.Handler):
    def do_GET(self):
        name=self.path.split("?")[0]
        match=re.fullmatch(r"/page-image/(\d{1,3})\.png",name)
        if match:
            if not self.safe_host():return self.json({"error":"Host not allowed"},403)
            page=int(match.group(1))
            if not 1<=page<=server.index.page_count:return self.json({"error":"Page not found"},404)
            cache=ROOT/"data/page-image";cache.mkdir(parents=True,exist_ok=True)
            target=cache/f"{page}.png"
            with PAGE_LOCK:
                if not target.exists():
                    temporary=target.with_name(f".{page}-{uuid.uuid4().hex}.png")
                    try:
                        pdf=ROOT/"data/curriculum.pdf"
                        renderer=ROOT/".local/render-page"
                        if renderer.is_file():
                            command=[str(renderer),str(pdf),str(page),str(temporary)]
                        elif shutil.which("pdftoppm"):
                            command=["pdftoppm","-f",str(page),"-l",str(page),"-singlefile","-scale-to","2520","-png",str(pdf),str(temporary.with_suffix(""))]
                        else:
                            return self.json({"error":"Page preview unavailable; open the original PDF"},503)
                        subprocess.run(command,check=True,timeout=20)
                        temporary.replace(target)
                    except (subprocess.SubprocessError,OSError):
                        return self.json({"error":"Page preview unavailable; open the original PDF"},503)
                    finally:
                        temporary.unlink(missing_ok=True)
            content=target.read_bytes()
            self.send_standard_headers("image/png",len(content))
            self.wfile.write(content)
            return
        asset=ASSETS.get(name)
        if not asset:return super().do_GET()
        if not self.safe_host():return self.json({"error":"Host not allowed"},403)
        content=(ROOT/"web"/asset[0]).read_bytes()
        self.send_standard_headers(asset[1],len(content));self.wfile.write(content)

if __name__=="__main__":
    print(f"CampusLens · http://{server.HOST}:{server.PORT} · {len(curriculum.courses)} parsed courses",flush=True)
    ThreadingHTTPServer((server.HOST,server.PORT),CampusLens).serve_forever()
