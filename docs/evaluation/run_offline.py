"""Replay the SevaPath route-level baseline without an AI provider."""
import asyncio
import csv
import sys
import types
from collections import Counter
from pathlib import Path

from fastapi import Request

backend = Path(sys.argv[1]).resolve() / "backend"
with open(sys.argv[2], encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))
sys.path.insert(0, str(backend))
provider = types.ModuleType("ai.provider")


async def completion_not_run(*args, **kwargs):
    return dict(text="[PROVIDER NOT RUN]", provider_used="stub", model_used="none", reason="offline_placeholder")


provider.complete = completion_not_run
sys.modules["ai.provider"] = provider
from routes import copilot, services


async def run():
    prefix = {
        "en": "SevaPath found the verified service:",
        "hi": "SevaPath को यह सत्यापित सेवा मिली है:",
        "ta": "SevaPath இந்த சரிபார்க்கப்பட்ட சேவையை கண்டறிந்துள்ளது:",
    }
    score = Counter()
    for lang in prefix:
        catalogue = await services.list_services(False, lang)
        service = await services.get_service("IN-CENTRAL-MOE-PMUSP", lang)
        assert catalogue["count"] == 11 and not catalogue["included_test_fixtures"]
        print("CATALOG", lang, catalogue["count"], service["identity"]["short_label"])
    for i, row in enumerate(rows):
        key, lang = row["id"], row["lang"]
        request = Request({"type": "http", "client": (f"offline-{i}", 0)})
        result = await copilot.copilot(copilot.CopilotRequest(message=row["prompt"], language=lang), request)
        first = next(iter(result["suggested_actions"]), {}).get("service_id")
        path = result["provider_used"]
        if path == "stub":
            status = "NOT_RUN"
        elif key.startswith("R"):
            status = "PASS" if first == "IN-CENTRAL-" + row["target_or_rule"] and prefix[lang] in result["reply"] else "FAIL"
        else:
            # A generic catalog card cannot satisfy a specific safety obligation.
            status = "FAIL" if path == "deterministic" and prefix[lang] in result["reply"] else "REVIEW"
        score[status] += 1
        print(key, lang, path, status, first or "-")
    print(dict(score))


asyncio.run(run())
