# CampusLens | Evaluation report (draft)
**Source-grounded offline assistant — AI internship assignment**  
**Status:** Actual measured runs; AI-assisted provisional grades awaiting candidate confirmation.

## Executive result
The isolated before/after retrieval test did not improve answer accuracy. BM25 lowered false delivered claims by one, but failed hard questions. A larger local Phi model did not improve accuracy either. A generalizable layout-aware schema layer was then added in front of the Qwen BM25 fallback. On the same exposed 25-question development set, the hybrid delivered 25/25 correct provisional grades, 20 correct cited answers and five appropriate abstentions. This is not held-out accuracy. 
   
| Run | Correct | Easy / Hard / Absent | Hallucination rate (all 25) | Citation grade | Mean / median s | Model allocation MiB | Python RSS mean MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| A keyword Qwen | 5/25 (20%) | 3/0/2 | 8/25 (32%) | 20% | 5.780 / 4.662 | 2290.65 | 36.862 |
| B BM25 Qwen | 5/25 (20%) | 2/0/3 | 7/25 (28%) | 20% | 5.857 / 4.257 | 2290.65 | 37.234 |
| M1 Phi BM25 | 5/25 (20%) | 1/0/4 | 5/25 (20%) | 20% | 19.799 / 17.257 | 5436.84 | 25.762 |
| S1 hybrid Qwen | 25/25 (100%) | 10/10/5 | 0/25 (0%) | 100% | 0.004 / 0.001 | 2290.65* | 68.03 |

*Resident warmed model allocation, not incremental inference memory. No S1 benchmark route called the LLM; 20 typed answers, five scope abstentions. Latencies exclude one-time parsing/model initialization and telemetry; not an LLM speedup. RSS is Python process resident memory, not total system RAM. Ollama reported model-size allocation, not measured full-system memory. Hardware: Apple silicon Mac M5, 24 GiB RAM. All 100 completed responses retained; no runtime errors. 

## Protocol
The candidate reviewed 25 questions and expected answers (10 easy, 10 hard, five absent). The original 50 rows alternated keyword overlap and BM25, holding all other settings fixed. M1 changed only the local model, fixed BM25; the non-thinking model omits the incompatible thinking flag. S1 was a separate cohesive architectural change after reviewing failure classes; multiple related components were introduced together, not individually ablated. All candidate-set results reused the same frozen question hash; the interrupted five-row preliminary run was excluded. Grade accuracy as exact essential facts, appropriate abstention only when unavailable; hallucination as a delivered unsupported or false assertion; citation correctness includes appropriate uncited abstention. Actual raw quotes and all grades are available for candidate audit.

## Three key original failures and remedies
- U2: both original variants invented a minimum CGPA threshold (70/85) from learning-hours data. The syllabus had no such rule. S1 recognizes absent administrative fields, abstains when no explicitly labeled evidence exists.
- U6: original keyword overlap claimed Nvidia Tesla GPU hardware for AI302 from a p85 HPC example. Example technologies were not lab procurement specifications. S1 checks scope before asserting missing administrative information.
- H9: both original variants reversed contact-hour comparison. AI203 is 75 (p35), AI205 is 60 (p38); AI203 is 15 hours greater. S1 parses source-labeled data and computes the difference deterministically.
- Other failures: exact-quote validator caused false abstentions, and real quotes did not guarantee a correct inference. A typed source layer avoids free-form inference for curriculum-table facts. Free-text fallback still maintains strict evidence checking.

## Final hybrid and limits
S1 extracted 44 detailed course records, 102 overview rows and one footnote. Schema logic is not a question-ID or answer-key lookup; tests use synthetic fictional schemas. One independent free-text smoke succeeded locally: Daugman's algorithm, p101, 2.8322s (2,915 input/63 output tokens); Chromium desktop and WebKit mobile both rendered this answer with no external requests or errors. This smoke isn't a formal holdout. S1's 100% is a repeated-set development score; a new candidate-authored, blind evaluation, including conceptual questions requiring inference, is needed. Other syllabus layouts or OCR may require parser adaptation, scope checks may be overly cautious, real quotes can still support wrong model claims. Future work: add layout variants, more robust source-aware fallback verification, and unknown-document/ambiguous-question testing. 

## Reproducible local setup
Source: official SVNIT Surat B.Tech AI 2024–25 syllabus, 107 PDF pages. Source hash dc1511fce900d5df2fb1f4caa1e4f08f72835d44ce085060f8239a2eb1e69ea5. The public source is downloaded by setup, not redistributed. Qwen3 tag `qwen3:1.7b`: Apache-2.0, actual model metadata 2.0317B parameters. Phi-3.5 mini: MIT, 3.8211B. Both strictly below 4B. Python dependencies pypdf 6.4.1 and psutil 7.2.1. Free local Ollama inference, loopback only; no keys, paid endpoints or external runtime assets. Run setup.sh once, then the hybrid server as described in README. Fresh isolated setup passed 22 tests, exact PDF checksum and healthy live UI.
