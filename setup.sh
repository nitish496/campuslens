#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
command -v ollama >/dev/null || { printf 'Install and start Ollama first: https://ollama.com/download\n'; exit 1; }
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10), "Use Python 3.10 or newer"'
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
mkdir -p data
if [ ! -s data/curriculum.pdf ]; then
  curl --fail --location --max-time 120 'https://www.svnit.ac.in/web/department/ai/pdf/curriculum/B.%20Tech/BTech-AI-2024-25-Curriculum-First_to_Fouth_Year-Syllabus.pdf' -o data/curriculum.pdf
fi
.venv/bin/python - <<'PY'
from rag import Index,document_hash
expected="dc1511fce900d5df2fb1f4caa1e4f08f72835d44ce085060f8239a2eb1e69ea5"
assert document_hash()==expected,"Source PDF changed; verify with the candidate before benchmarking"
index=Index.from_pdf()
assert index.page_count==107
print("Verified curriculum:",index.page_count,"pages;",len(index.chunks),"passages")
PY
ollama list | grep -q '^qwen3:1.7b ' || ollama pull qwen3:1.7b
.venv/bin/python -m unittest discover -s tests -v
mkdir -p .local data/page-image
if [ "$(uname -s)" = "Darwin" ] && command -v swiftc >/dev/null; then
  swiftc tools/render_page.swift -o .local/render-page
elif command -v pdftoppm >/dev/null; then
  printf 'Using local Poppler PDF render.\n'
else
  printf 'For inline PDF pages, install Xcode Command Line Tools (macOS) or Poppler (Linux). The full PDF link still works.\n'
fi
printf '\nSetup complete. Start with .venv/bin/python launch.py and visit http://127.0.0.1:8780\n' 
