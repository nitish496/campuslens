# CampusLens evaluation — provisional reviewer draft

**Review status:** All 50 local model responses are real, preserved in `raw.jsonl`. The grades are an AI-assisted, source-grounded draft for Nitish to inspect and confirm; they are not claimed as his completed human review. No accuracy result should be promoted to final until the candidate confirms grading. The earlier five-row interrupted exploratory run is excluded.

## Experiment

Candidate-reviewed frozen set: 10 easy, 10 hard, 5 absent. Official 107-page SVNIT AI syllabus, same document hash, Qwen3:1.7b tag (Ollama reports 2.0B parameters), Q4_K_M quantization, model digest in manifest; 24 GiB Mac arm64. Same chunks, prompt, model, seed, context, top-six evidence and quote/citation gate. Only retrieval ranking changes: unique keyword overlap → BM25 weighting. Model warm-up excluded; alternating A/B order for each question. All 50 requests completed; no transport errors. Timings are actual local elapsed response seconds, excluding telemetry and preparation.

| Metric | Baseline: keyword overlap | BM25 candidate |
|---|---:|---:|
| Draft correct answers | 5 | 5 | 
| Draft answer accuracy | 20% | 20% |
| Draft hallucinations / 25 | 8 | 7 |
| Draft hallucination rate / all 25 | 32% | 28% |
| Draft hallucination rate / substantive answered only | 72.73% | 77.78% |
| Draft citation correctness (correct abstention counts as correct) | 20% | 20% |
| Measured mean response time | 5.78 s | 5.857 s |
| Measured median response time | 4.662 s | 4.257 s |
| Mean loaded-model allocation | 2290.65 MiB | 2290.65 MiB |
| Mean model VRAM allocation estimate | 2290.65 MiB | 2290.65 MiB |
| Mean Python process RSS | 36.862 MiB | 37.234 MiB |
| Substantive answers returned | 11 | 9 |
| Abstentions returned | 14 | 16 |
| Easy correct | 3/10 | 2/10 |
| Hard correct | 0/10 | 0/10 |
| Absent correct | 2/5 | 3/5 |

A hallucination here is a materially false or unsupported assertion **in the delivered answer**; a rejected invalid quote/citation becomes an abstention and is not a delivered hallucination. This does NOT measure all unreturned raw generation errors; the runner stores the delivered answer and validation reason instead of invalid internal text. On Apple unified memory, Ollama loaded model allocation and VRAM are overlapping estimates; do not add them to each other or imply they represent total machine usage. Python RSS separately measures the benchmark process.

Validation reasons:
- Baseline: {'invalid_quote': 9, 'answered': 11, 'invalid_citation': 1, 'model_abstained': 4}
- BM25: {'invalid_quote': 11, 'answered': 9, 'invalid_citation': 2, 'model_abstained': 3}

**Conclusion:** BM25 did not demonstrate an accuracy improvement on this difficult set. Both draft accuracy estimates are 20%. BM25 traded some false answers for abstentions, reduced delivered hallucinations by 1 on these 25 questions, and increased measured mean latency. The hard-question accuracy exposes a large reliability gap. A 25-item single-document development experiment cannot establish general performance.

## Three serious observed failures and next fixes

1. **U2 — bogus academic eligibility.** Both variants assert CGPA values derived from the notional-learning-hours column (PDF pp. 1–2). The document contains no eligibility threshold. A plausible but unsupported answer is harmful. Next fix: parse table headers into labeled typed cells; explicitly reject claims when the requested field is missing, rather than treating nearby numbers as facts.
2. **U6 — wrong cross-course evidence.** Baseline claimed Nvidia Tesla GPU for AI302 practicals, citing p85's HPC hardware examples. That is not evidence of actual lab provision. Next fix: preserve course identity and evidence scope when retrieving and checking a claim; use cross-course near-miss tests. BM25 correctly abstained.
3. **H9 — arithmetic and course attribution error.** Both variants reversed the true comparison: AI203 has 75 contact hours (p35), while AI205 has 60 (p38); AI203 has 15 more. Baseline treated DBMS lecture hours as total; BM25 invented other hours. Next fix: group continuation pages by course and calculate comparisons over validated typed totals using deterministic arithmetic.

Additionally, exact-quote validation prevented numerous unsupported responses but rejected many answerable questions (e.g., E1 and H2). Do not relax it indiscriminately: use source spans selected by exact IDs and deterministic excerpt rendering, with separate semantic checks. Any next experimental implementation must use original retained results as an honest baseline, declare the modification before evaluation, and use a fresh candidate-authored independent holdout to avoid overstating generalization.

## Evidence and review instructions

- `questions_frozen.csv`: precise, reviewed input set; SHA-256 in manifest.
- `review.csv`: original untouched output rows, grade columns empty.
- `raw.jsonl`: original per-run output, exact delivered citation excerpts and retrieval scores.
- `review_draft.csv`: all 50 responses, expected/actual pages, exact citation quotes, provisional 0/1 rubric scores and explanations for candidate review.
- `paired_review_draft.csv`: 25 side-by-side paired rows.
- `draft_summary.json`: computed measured metrics and provisional summary values.
- `manifest.json`: run metadata and reproducibility hashes.

Candidate: open the draft reviewer sheet, inspect each answer against your expected answer and PDF, record/confirm your judgments, and preserve all original responses. Once confirmed, the provided summarizer can compute the final scores from the reviewed file. No results have been tuned after seeing the set.
