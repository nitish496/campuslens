# CampusLens — private curriculum intelligence

A small, fully local document-QA prototype for the Reducate.ai AI and Data Science selection exercise. No account, API key, hosted inference, telemetry or CDN is needed during use.

## Run it (macOS/Linux)

Prerequisites: [Ollama](https://ollama.com/download) running locally, Python 3.10+ and about 2 GB of available disk. Internet is required **once** for downloading the model, PDF and dependencies, not for querying. On a typical broadband connection the setup can fit within 10 minutes; slower downloads may take longer.

```sh
bash setup.sh
.venv/bin/python server.py
```

Open http://127.0.0.1:8766. For Apple Silicon Homebrew Python, use `PYTHON=/opt/homebrew/bin/python3.12 bash setup.sh` if the system Python is older. The existing Ollama installation can be reused. The server binds only to loopback; do not expose it publicly. Stop the server with Ctrl+C. No source PDF is redistributed in Git: setup downloads it from the official institution and verifies the SHA-256 hash. Code is original and separate from the PDF and model licenses.

## Data and model

- **Source:** [SVNIT Surat, B.Tech Artificial Intelligence 2024–25, first-to-fourth-year curriculum](https://www.svnit.ac.in/web/department/ai/pdf/curriculum/B.%20Tech/BTech-AI-2024-25-Curriculum-First_to_Fouth_Year-Syllabus.pdf), 107 physical PDF pages, every page text-extractable. Downloaded December 27, 2026. Page numbers refer to the actual PDF viewer.
- **Fingerprint:** `dc1511fce900d5df2fb1f4caa1e4f08f72835d44ce085060f8239a2eb1e69ea5`.
- **Model:** [Qwen3 1.7B](https://ollama.com/library/qwen3:1.7b), Apache 2.0, below 4B parameters (Ollama reports 2.0B parameters for the qwen3:1.7b Q4_K_M tag). The run manifest records the exact model digest.
- **Runtime:** Ollama's [local chat API](https://docs.ollama.com/api/chat), at `127.0.0.1:11434`, JSON structured output, thought mode disabled, temperature 0, context 8192, max output 400 tokens, no prior conversations.

## Architecture

```
Official PDF -> pypdf page extraction -> remove repeated page header
             -> overlapping within-page text chunks -> inverted term counts
Question     -> tokenize -> ranked top-six chunks -> local Qwen JSON response
             -> valid citation-ID and exact-quote check -> answer OR abstention
             -> exact extracted original passages + links to PDF pages
```

Pages are split into 280-word chunks with 55-word overlap; a chunk never crosses a PDF page. Both experimental variants use the same source, chunking, model, prompt, seed, context, evidence count and validation. The **only changed variable** is retrieval scoring:

| Version | Retrieval |
|---|---|
| Baseline | Count distinct query terms present in a chunk |
| Improved candidate | BM25 (IDF, term saturation and chunk-length normalization) |

BM25 emphasizes rare terms and course codes rather than common words. It is a hypothesis, not an assumed win. Results must be measured. The model is prompted to abstain when excerpts are insufficient. Missing or invented citation IDs and non-verbatim quotes are rejected deterministically. Valid IDs only verify provenance, not semantic entailment, so candidate review is necessary.

## Evaluation

The assignment requires the candidate to write the 25 questions. The blank `eval/questions.csv` contains exactly 10 easy, 10 hard and 5 absent rows; fill them before running. For answerable questions, write the expected answer and expected **physical PDF pages** separated by pipes (e.g., 12|13). For absent questions, enter `NOT_FOUND` as expected_answer and leave expected_pages blank. Do not generate the set from AI or tune it after seeing model results.

```sh
.venv/bin/python eval/run.py --questions eval/questions.csv
```

The runner freezes and hashes the candidate-authored question set, warms the model without scoring, then alternates A/B order for each question. It records actual answers, cited/retrieved pages and IDs, latency, Ollama's loaded model allocation, VRAM allocation estimate, Python process RSS, token counts and any error. All raw responses and model/document/version metadata go into a timestamped `eval/runs/` folder.

Open `review.csv` and manually grade all 50 rows against the frozen answer and PDF:
- **correct_0_or_1:** 1 only when all required answer facts are supported and correct; an absent question earns 1 only when the assistant abstains without asserting unsupported facts.
- **hallucinated_0_or_1:** 1 for any material unsupported or incorrect assertion, even if part of the answer is right. An honest abstention is not a hallucination, but may be an accuracy failure.
- **citation_correct_0_or_1:** 1 when all necessary claims are backed by the cited passages; correct abstentions have no citation and score 1. Use review notes for ambiguous cases and three worst failures.

```sh
.venv/bin/python eval/summarize.py eval/runs/<timestamp>/review.csv
```

The summary refuses missing scores, missing results and unresolved runtime errors; it computes answer accuracy, hallucination rate across all 25, category accuracy, citation correctness, mean latency, mean Ollama loaded model allocation and Python RSS, and abstention count. Response latency includes retrieval + local inference + validation, excludes memory telemetry and excludes one-time indexing/warm-up. Loaded model allocation from Ollama is a runtime estimate, not total system RAM use; VRAM and RSS can overlap on unified-memory Macs, so do not add them. Exact score and trade-off claims must come from the generated report. Document worst failures and next fixes after scoring.

## Verification and limitations

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Synthetic test data verifies chunk-to-page mapping, retrieval and rejection of invalid/missing citations and invented quotes; it is independent of the candidate's benchmark. The local UI shows exact extracted evidence and page hyperlinks, latency, retrieval method and model memory estimate. It renders all model outputs as text rather than HTML. It rejects non-local Host headers and cross-origin browser POSTs; it never executes PDF instructions. No private data needed.

Limitations: PDF tables can lose visual structure, small models can misinterpret text, lexical retrieval misses paraphrases, and automated validation cannot prove answer correctness. This is a single-public-document proof of concept, not a production university policy system. Future production work would require reliable table extraction, semantic evaluation, policy/version controls and IT-managed access.

## Submission checklist

Candidate verifies 25 self-authored questions, completes both evaluations and adds the three worst observed failures. Include README and repo link, the two evaluation tables, university scoring sheet, 3-minute product demo/pitch, a separate 1–2 minute personal interview (camera on, no script reading) and one-page tools/time/week-one note. Record actual tools used and the real time spent; do not imply completely unaided work. Test the final folder link in a private window. No auto-publication or submission from this project.
