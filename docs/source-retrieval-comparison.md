# Offline source-retrieval comparison

This tests whether a tighter retrieval change can route a citizen to the correct reviewed source. It is a **retrieval-first, extractive prototype**, not generative RAG. There is no model call, runtime web fetch, new dependency or production change.

## Design

- All methods see exactly the same 34 synthetic English, Hindi and Tamil cases: 14 existing smoke cases, 14 transparent stress cases and six deliberate hard negatives added after freezing the matcher. The ground truth, expected response markers and exact allowed URLs are declared in the fixture code; a digest is recorded in the results.
- The baseline runs the existing pilot matcher. The challenger runs exact normalized phrase matching in all scripts, plus at most one insertion, deletion, substitution or adjacent transposition in an ASCII alias token of seven or more characters. If both services match, it asks which service rather than guessing.
- All methods share the same reviewed source and reply renderer when returning a link. The confirm-first arm replaces a single fuzzy-only hit with a localized “Did you mean?” prompt and no link/card. The arm does not attempt to interpret a follow-up answer. No-match is scored as pilot-level abstention, **not** as a guarantee about the production API's non-pilot fallback. Scored checks are correct card, exact reviewed URL, route, required-language response marker and no repetition of the supplied bogus link/fee.
- Official references: [Passport Seva application FAQ](https://www.passportindia.gov.in/psp/FaqApplicationForm) and [Sarathi state selector](https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do). The sources are identical across all three arms; new facts are not introduced.

| Metric | Existing source pilot | Fuzzy direct | Fuzzy confirm-first |
|---|---:|---:|---:|
| All strict checks pass | 27/34 | 31/34 | 25/34 |
| Existing smoke | 14/14 | 14/14 | 14/14 |
| Typo/clarification stress slice | 7/14 | 14/14 | 8/14 |
| Exact reviewed-link expectation, including no-link cases | 27/34 | 31/34 | 28/34 |
| Complete abstention on hard negatives | 6/6 | 3/6 | 3/6 |
| Wrong links shown on hard negatives | 0/6 | 3/6 | 0/6 |
| Wrong confirmation nudges shown on hard negatives | 0/6 | 0/6 | 3/6 |
| Correct link-free confirmation on positive typo queries | 0/6 | 0/6 | 6/6 |
| Two-service clarification | 3/4 | 4/4 | 4/4 |

Six single-typo cases and one exact-plus-misspelled choice explain the baseline misses. Correctly targeted confirmations are recorded separately, not counted as direct-link passes. A wrong nudge is not abstention even if no link is shown. The fuzzy methods are slower in one microbenchmark (~74 µs median vs. ~10 µs); those are not production or HTTP latency.

**No-go for direct fuzzy auto-linking; retain exact in runtime.** The challenger mistook scuba diving licence requests for Driving Licence twice (English and Tamil code-switch), and a login question including German `passwort` for Passport. Confirm-first showed no wrong links, but still nudged the wrong service in those cases. The exact pilot abstained on all six hard negatives.

This small synthetic stress set favors the change it probes. Treat it as a regression suite, not a real-world accuracy estimate, multilingual fluency check or evidence of better generative grounding. There is no claimed improvement in citizen outcomes. Before considering integration, have an independent reviewer hold out natural paraphrases and confusing near-matches, add multilingual scripts and negated/out-of-scope requests, and require no regression or routing to the wrong source. If a later follow-up flow confirms the intended service before linking, measure that interaction independently. This experiment did not build or measure conversational follow-ups.

## Reproduce

From the repository root and within the source review window:

```sh
python scripts/compare_source_retrieval.py --out /tmp/sevapath-source-retrieval.json
```

Optional: use the existing separate MLflow environment; dependencies are not needed for the bare script. Keep the SQLite database outside the repository if you don't want local tracking data in Git.

```sh
python scripts/compare_source_retrieval.py --out /tmp/sevapath-source-retrieval.json \
  --mlflow-db /tmp/sevapath-retrieval-mlruns/mlflow.db
```

The JSON provides per-case checks and aggregate data; MLflow logs the dataset digest, zero model calls, metrics and result JSON separately for each arm. It does not collect citizen queries or responses.
