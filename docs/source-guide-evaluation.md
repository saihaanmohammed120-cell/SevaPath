# Source-backed guide: branch preview

This narrow experiment is independent of the current Copilot and uses the same two dated official references as the homepage checklists. Input and results stay in React state; this feature makes no provider or backend calls, stores no questions, and asks for no personal details. Nothing submits an official application.

- **Answer**: give reviewed preparation steps, source and review date for a supported request.
- **Clarify**: when the query could be about either service, ask one question; links appear only once the person chooses a service.
- **Abstain**: no link or guessed answer for requests outside reviewed scope, including personal fees, approval, authentication, and timelines.
- **Stale**: withhold guidance if the source review is out of date or invalid.

The guide uses conservative multilingual patterns, not generative RAG, and intentionally declines unsupported phrasing. Generic fallback and source freshness do not certify the underlying site availability at request time.

## Reproduce

```sh
git fetch origin feat/official-source-pilot
tmp=$(mktemp -d)
for f in source-pilot.cjs reviewed-data.json; do
  git show 8a978e1:frontend/pilot/$f > "$tmp/$f"
done
LEGACY_GUIDE="$tmp/source-pilot.cjs" node eval/compare-source-guide.cjs
node --test eval/source-guide.test.cjs
```

| Label/link metric | Earlier draft PR 13 | This preview |
|---|---:|---:|
| Matched expected behaviour | 13/30 | 30/30 |
| Disallowed links | 12 | 0 |
| Correctly linked supported requests | 10/11 | 11/11 |
| Model calls per request | 0 | 0 |

"Disallowed link" means a link where the expected action was clarify or abstain, or a link to the wrong source. It does **not** mean the URL itself was broken. These are hand-authored English/Hindi/Tamil cases designed to expose known classes of mistakes, not a random sample, independent holdout, or live production measurement. The six challenge rows are separately reported for transparency. Local timing is informational, not a browser SLA or cost estimate. No MLflow service, new provider billing, or second agent is needed for this test.

## Open the preview

Use the Vercel branch preview URL with `?source-guide=preview&lang=en`. For a local build:

```sh
cd frontend
REACT_APP_SOURCE_GUIDE_PREVIEW=true npm run build
python -m http.server 4180 --bind 127.0.0.1 --directory build
```

Then open `http://127.0.0.1:4180/?source-guide=preview&lang=en`. Browser regression: with Python Playwright and Chromium available, run `python eval/check_source_guide_browser.py` from the repository root, setting `SEVAPATH_BROWSER_BINARY` when using system Chromium.

Do not merge based only on this benchmark. Next: gather unseen phrasing, especially Tamil inflections and mixed-language questions; measure clarification completion, missed coverage and unsupported answers before broadening scope.
