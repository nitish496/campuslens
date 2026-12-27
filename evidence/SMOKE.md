# Separate engineering smoke checks
Not candidate evaluation questions and not included in the benchmark metrics.
Actual hybrid API: true BM25 + Qwen fallback answered Daugman’s algorithm, PDF p101, 2.8322s, 2,915 prompt/63 output tokens. Typed course-title request succeeded with exact p101 evidence, no model inference.
Playwright Chromium 1440×960 and WebKit 390×844 both successfully asked the same free-text smoke question through UI, rendered one cited source plus a local-model route hint; no external requests, JavaScript errors, or horizontal overflow. Fresh isolated setup passed all 22 automated tests.
