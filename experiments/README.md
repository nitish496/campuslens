# Post-baseline development experiments

The initial official 50-row experiment is frozen at `eval/runs/20261227T122049Z`.
The earlier stopped five-row exploratory run is excluded permanently.

- M1: `model_only.py` imports unchanged v1 retrieval, prompt, chunks and citation validation; the only model behavior change is local Phi-3.5-mini 3.82B MIT in place of Qwen3 1.7B tag. BM25 fixed. Non-thinking model does not need thinking flag, logged by capability. Repeated reviewed set is **development**, not unbiased holdout.
- S1: `structured.py` and `structured_run.py` add one cohesive curriculum-schema and deterministic fact layer in front of unchanged BM25 + chosen local model fallback. This structural experiment has multiple related components (layout-preserving typed extraction, course-linked continuation pages, deterministic arithmetic, source-span citations, absent administrative field guard); it is not a separate causal ablation of each component. All components are general, with no candidate question IDs, expected answers, or source course values hardcoded. Synthetic fixtures use fictional records. Only the measured route results count; any deterministic answer bypasses inference and must be disclosed in latency analysis. Use a fresh independently authored holdout to assess generalization later.

These scripts retain raw outputs, frozen questions, explicit experiment identity and source/model code hashes. No production deployment or automatic publication.
