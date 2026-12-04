# SevaPath: 90-second recording guide

**Goal:** Show how an English, Hindi, or Tamil speaker can find a public service and prepare a document checklist, without portraying SevaPath as the government application portal or claiming that all generated answers have been checked.

| Time | On screen and what to say |
|---|---|
| 00–12 s | Open [SevaPath](https://sevapath.vercel.app/). “This helps you figure out your next step for an Indian public service. It does not file or approve your application.” |
| 12–28 s | Search for PM-USP Scholarship. Open the result, show its official source, then switch from English to Tamil and show the same service. Hindi is another supported catalog language. |
| 28–52 s | Walk through Eligibility and Documents using made-up examples. Explain that eligibility output is guidance, not an official decision. Show one sample checklist item. |
| 52–65 s | Show Procedure and Application. Point to the official portal handoff, without submitting anything, signing in, or showing personal records. |
| 65–77 s | Show the offline result for an exact catalog question such as “Passport application.” Explain this is deterministic catalog matching, not proof of the live AI’s accuracy. |
| 77–90 s | Show the offline baseline: **9 pass, 3 fail, 8 not scored**. Example: a passport authenticity question got a generic service card instead of a warning that uploading a document does not authenticate it. “My next fix is to keep broad matches from overriding those safety answers.” |

## Live smoke checks (4 December 2026)

Read-only GET requests to the public deployment:

| Endpoint | Observed result |
|---|---|
| [Frontend home](https://sevapath.vercel.app/) | HTTP 200; HTML contained “SevaPath”. |
| [Backend health](https://sevapath-backend.vercel.app/api/health) | HTTP 200; `{"ok":true}`. |
| [Tamil catalog](https://sevapath-backend.vercel.app/api/services?lang=ta) | HTTP 200; `count: 11`, `included_test_fixtures: false`. |

These checks verify availability and the reported catalog count at that time, not live AI accuracy. The separate offline evaluation did not call the production AI provider.

**Before sharing:** Record the walkthrough on your demo browser, check that no account or personal data appears, and keep the failure in the cut. This is a recording guide, not a recorded demo.
