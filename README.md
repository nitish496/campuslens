# CampusLens — offline curriculum assistant

![Actual desktop application showing a cited local answer and PDF page](docs/campuslens-desktop.jpg)

[Mobile example](docs/campuslens-mobile.jpg) · [Photo attribution](PHOTO-CREDIT.md)

A local, source-grounded AI assistant for the 107-page SVNIT Surat B.Tech AI 2024–25 curriculum. This submission-ready hybrid edition uses the approved editorial design by default, preserving the earlier RAG implementation and all completed experiment records.

## Run locally

Prerequisites: Python 3.10+, Ollama installed and running, about 2 GB for the Qwen model plus runtime memory. Tested on Apple silicon macOS, 24 GiB RAM. macOS with Xcode Command Line Tools provides sharp local PDF previews; Linux can use Poppler (pdftoppm), not tested. The full PDF link remains available if no raster renderer is installed. Setup requires internet initially; answering does not.

```sh
bash setup.sh
.venv/bin/python launch.py
```
Open http://127.0.0.1:8780. The setup compiles the local PDFKit renderer where available, installs pinned pypdf 6.4.1 and psutil 7.2.1, pulls the model only if absent, downloads the official PDF, checks its exact hash and 107 pages, and runs all 22 tests. Fresh setup was verified independently on the Mac with an already installed model; fresh model download time depends on network speeds. No API keys or paid model endpoints.

Source PDF: [SVNIT official curriculum](https://www.svnit.ac.in/web/department/ai/pdf/curriculum/B.%20Tech/BTech-AI-2024-25-Curriculum-First_to_Fouth_Year-Syllabus.pdf). SHA-256 dc1511fce900d5df2fb1f4caa1e4f08f72835d44ce085060f8239a2eb1e69ea5. Public official source; redistribution permission was not established, so the source is fetched rather than bundled. Page numbers are physical PDF pages.

Model: [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B), Apache-2.0, Ollama `qwen3:1.7b`, local tag reported 2,031,739,904 parameters (<4B), Q4_K_M, digest 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7. Optional model-only experiment: [Phi-3.5 mini](https://huggingface.co/microsoft/Phi-3.5-mini-instruct), MIT, 3,821,079,648 parameters, local quantized tag `phi3.5:3.8b-mini-instruct-q4_K_M` and digest in manifest. That experiment is not required for final app.

## Architecture
1. Extract layout-preserving text and page-linked passages; parse overview rows, course headers, syllabus topics, contact hours, practical lists and footnotes.
2. Route supported schema queries to typed facts, comparisons and deterministic arithmetic. Attach an exact source span or page snapshot, verified against source page text.
3. Guard absent administrative fields where the document lacks labeled evidence, then route remaining free-text questions to BM25 top-6 retrieval and the local Qwen model. Require exact cited quotes; abstain when evidence is insufficient.
4. JSON API serves an accessible, responsive local UI, with evidence links to PDF physical pages, route/timing and diagnostics. Requests are restricted to the loopback host, serialized, and rendered as text. No telemetry, external assets or uploaded data.

The original baseline remains available in the retrieval selector; it is intentionally weaker for comparison. The default is the hybrid. The original v1 server can be run separately using `.venv/bin/python server.py` (port 8766).

## Evidence and reproducibility
All 100 completed responses are retained: 50 original paired baseline/BM25, 25 model-only Phi, 25 S1 structural development. The interrupted five-response preliminary run is excluded. Exact reviewed candidate question file (SHA eb893ff68a22683087ca5f79e230f43f540b4ed490c77dac612d3ae943f3056d) is frozen separately in all runs. `review.csv` is the untouched review form; `review_draft.csv` is AI-assisted provisional source-grounded grading needing candidate confirmation. Raw outputs include evidence, timings, model allocation, Python RSS and token counts where available.

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python eval/run.py --questions eval/runs/20261227T122049Z/questions_frozen.csv
.venv/bin/python experiments/structured_run.py --model qwen3:1.7b --comparison eval/runs/20261227T122049Z
```

Check the exact frozen file name in each run directory. See `experiments/README.md` for the isolated model substitution and structural variant. New runs create new evidence folders and must not replace recorded outputs. Stop concurrent inference before benchmarking. Repeating the same questions does not create an independent holdout.

## Measured outcome (draft grades, candidate confirmation pending)
| Condition | Correct | Hallucinations /25 | Mean latency | Loaded model allocation |
|---|---:|---:|---:|---:|
| Qwen keyword overlap | 5/25 (20%) | 8 | 5.780s | 2290.65 MiB |
| Qwen BM25 | 5/25 (20%) | 7 | 5.857s | 2290.65 MiB |
| Phi BM25 (model-only) | 5/25 (20%) | 5 | 19.799s | 5436.84 MiB |
| Qwen hybrid S1 (same exposed set) | 25/25 (100%) | 0 | 0.004s | 2290.65 MiB resident |

S1: 20 structured responses + five scope abstentions, zero LLM calls for these 25; 0.004s is warm routing response, not model generation or cold startup. Python RSS mean 68.03 MiB; the Ollama-reported allocation is the loaded model estimate, not incremental inference cost or full-system RAM. Exact citation grades also provisional. Independently smoke-tested a free-text request, Qwen produced Daugman’s algorithm cited to p101 in 2.8322s; this one smoke isn't a formal accuracy benchmark. See the report for failure cases, limits and improvement options.

S1 was designed after reviewing the original failure classes and used the same candidate set; the score is a development-set result, not out-of-sample accuracy. Generalizable parser logic has synthetic parameterized tests and no candidate answer constants or question-ID rules. The architecture is document-schema specific; unknown layouts, ambiguities, stale curriculum, OCR and conceptual fallback can fail. The small model may produce wrong claims even if a quote is genuine. Use a new candidate-authored holdout and human review to assess generalization before making stronger claims.

No deployment or publication. Application code licensing is not declared; model licenses above apply to the models.

## Editorial interface

The default visual interface uses the original 3098×3600 CC0 Library of Congress photograph, stored locally. PDF previews are generated locally at roughly 1781×2520 pixels using PDFKit (or Poppler), selected automatically from the cited physical page. Each source can select its own preview, and the original PDF opens at the exact page for zoom. No background blur or model calls are used to render PDF pages. The screenshots are from the real local app using an independent smoke query, not a benchmark question.
