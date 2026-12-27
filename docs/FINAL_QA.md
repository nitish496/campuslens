# Final verification

Approved V6 design is the default at http://127.0.0.1:8780/ (no query flags).
Fresh isolated setup on macOS M5/24 GiB:
- pinned dependencies installed, exact 107-page PDF downloaded and SHA-256 verified.
- local Qwen model reused without another download.
- PDFKit page renderer compiled, 22 automated tests passed.
- Chromium desktop 1440×960 and WebKit mobile 390×844: ready and answered states passed responsive/browser accessibility checks, with a real independent typed smoke question. Keyboard focus reached the answer; preview switched from physical page 1 to cited page 101, at 1781×2520 pixels and link /curriculum.pdf#page=101. Browser requests to non-loopback destinations were blocked and no external requests or JS errors were recorded.
- Separate actual local free-text fallback smoke: "Which iris recognition algorithm is named in AI461?" → Daugman's algorithm, exact PDF page 101 source, original_rag route, 3.9242 seconds, 2915 prompt tokens. Not a formal benchmark row.
- Screenshots show actual local answer with physical PDF page (independent smoke, not candidate set), no native browser chrome or personal tabs. The keyboard focus state was tested separately.
- Design lint: zero errors; three expected specificity warnings for hidden/focus/reduced-motion overrides.
- Original benchmark raw outputs and question files remain unchanged. The reported S1 grades are AI-assisted provisional source-grounded review, repeated exposed development set (not blind holdout).

The initial setup uses the internet to obtain the official source, dependencies and model if not present. Runtime is loopback only. Linux/Poppler preview fallback is provided but not tested; on macOS the PDFKit route was verified.
