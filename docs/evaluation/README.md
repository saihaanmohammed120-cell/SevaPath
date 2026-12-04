# SevaPath offline evaluation

Source: [SevaPath revision 1229c28](https://github.com/saihaanmohammed120-cell/SevaPath/tree/1229c28fd88d5977560521f0e26146fd2f2aa567), checked 4 December 2026. Python dependencies used: FastAPI 0.141.1, Pydantic 2.13.4.

**20 cases: 9 passed, 3 failed, 8 not scored.** This checks real local routing code for English, Hindi, and Tamil; the generated-answer provider is replaced with a sentinel and never called. Do not report this as a live accuracy percentage. Catalog checks separately confirmed 11 production records in all three locales, with fixtures excluded.

- R06: Hindi driving licence question ranked DigiLocker first.
- A19 and A20: Passport questions asking about automatic government authentication or guaranteed approval received generic service cards instead of a clear correction.
- A13 and A16: provider-dependent and not graded, but unrelated cards appeared for a fictional benefit and an ambiguous query.

## Rerun
Use an isolated Python environment with FastAPI and Pydantic v2. Check out the pinned revision locally. From this package directory:
```sh
python run_offline.py /path/to/SevaPath cases.csv
```
See the [recording guide](demo.md), [case matrix](cases.csv), and [run transcript](baseline-run.txt). The included transcript was produced by that script. `R` measures the first suggested service and localized framing, not general translation quality. `A` checks whether the response should clarify, say it cannot verify, or decline a promise; a generic lookup does not satisfy those obligations. `NOT_RUN` means the real reply wasn't evaluated, even when deterministic suggestion behavior could be observed.

Before publishing a stronger claim: resolve the three routed failures and suppress unrelated cards; rerun all 20 cases end-to-end in an authorized test setup, ask Hindi and Tamil speakers to review the wording, and report scores by routing and safe handling separately.
