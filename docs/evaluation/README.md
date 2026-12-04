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

## Fixed candidate (still a draft)

[PR #9 at `97d2ed3`](https://github.com/saihaanmohammed120-cell/SevaPath/tree/97d2ed36bf9ce5ac27a7b6d73a633820075c5758) scored **12 passed, 0 failed, 8 not scored** with the same 20 prompts and provider stub (FastAPI 0.110.1 and Pydantic 2.14.4 for this rerun; the baseline rerun in that environment was byte-for-byte identical to the original transcript). The [candidate transcript](candidate-run.txt) is separate from the unchanged baseline transcript and case matrix. Use the same rerun command with a local checkout of the fixed candidate to reproduce it.

The two passport cases pass only for the expected localized correction and next step, the deterministic clarification route, and a single Passport Application card. Generic replies fail; unmodeled local responses can be marked `REVIEW` for human inspection, not counted as passes. Run the scorer tests from this directory with `python -m unittest test_run_offline`. The candidate result does not measure live AI accuracy, cover all passport phrasings, or show that the provider-dependent cases are fixed.
