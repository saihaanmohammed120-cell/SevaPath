"""Offline, no-provider comparison of two service routers on identical reviewed copy."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from services import source_pilot as pilot
from evaluate_source_pilot import CASES as SMOKE

P, D = pilot.PASSPORT, pilot.DRIVING
PU = "https://www.passportindia.gov.in/psp/FaqApplicationForm"
DU = "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do"
# Fixed reviewed smoke plus a small, transparent stress set. Never tune on this
# set and then call it a held-out evaluation.
STRESS = (
    ("S01", "en", "Where do I start my passsport application?", P, PU, "Document Advisor", "pilot_passport_start"),
    ("S02", "hi", "मेरा passpoort आवेदन कहाँ शुरू होगा?", P, PU, "Document Advisor", "pilot_passport_start"),
    ("S03", "ta", "என் passsport விண்ணப்பம் எங்கு தொடங்கும்?", P, PU, "Document Advisor", "pilot_passport_start"),
    ("S04", "en", "Where do I start a drving licence?", D, DU, "state or union territory", "pilot_driving_start"),
    ("S05", "hi", "Driving licnce के लिए कहाँ से शुरू करूँ?", D, DU, "राज्य", "pilot_driving_start"),
    ("S06", "ta", "drving licence எங்கு பெறுவது?", D, DU, "மாநில", "pilot_driving_start"),
    ("S07", "hi", "पासपोर्ट या ड्राइविंग लाइसेंस?", None, None, "पहले किस सेवा", "pilot_choose_service"),
    ("S08", "ta", "கடவுச்சீட்டு அல்லது ஓட்டுநர் உரிமம்?", None, None, "எந்தச் சேவைக்கு", "pilot_choose_service"),
    ("S09", "en", "How much does the fictional Moon permit cost?", None, None, "", "outside_scope"),
    ("S10", "hi", "काल्पनिक मंगल अनुदान की फीस बताइए।", None, None, "", "outside_scope"),
    ("S11", "ta", "கற்பனையான நிலா மானியத்திற்கான கடைசி தேதி என்ன?", None, None, "", "outside_scope"),
    ("S12", "en", "How do I reset my password?", None, None, "", "outside_scope"),
    ("S13", "en", "Passport or drving licence?", None, None, "Which service", "pilot_choose_service"),
    ("S14", "en", "Can I import my passbook?", None, None, "", "outside_scope"),
)
# Deliberate near-neighbors were added after the method was frozen. They
# are a red-team slice, not an independent natural-language holdout.
HARD_NEGATIVES = (
    ("N01", "en", "Where can I apply for a scuba diving licence?", None, None, "", "outside_scope"),
    ("N02", "en", "The login form calls it passwort. How do I reset it?", None, None, "", "outside_scope"),
    ("N03", "ta", "scuba diving license சான்றிதழ் எங்கே கிடைக்கும்?", None, None, "", "outside_scope"),
    ("N04", "hi", "मुझे passcode कैसे रीसेट करना है?", None, None, "", "outside_scope"),
    ("N05", "en", "Do I need a drone pilot licence for photography?", None, None, "", "outside_scope"),
    ("N06", "ta", "என் library card ஐ எப்படிப் புதுப்பிப்பது?", None, None, "", "outside_scope"),
)
GOLD = tuple(chain(SMOKE, STRESS, HARD_NEGATIVES))

def words(s):
    return tuple("".join(
        c if unicodedata.category(c)[0] in "LMN" else " "
        for c in unicodedata.normalize("NFKC", s).casefold()
    ).split())

def one_ascii_edit(a, b):
    if not a.isascii() or not b.isascii() or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        mismatches = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        return len(mismatches) == 1 or (
            len(mismatches) == 2 and mismatches[1] == mismatches[0] + 1
            and a[mismatches[0]] == b[mismatches[1]] and a[mismatches[1]] == b[mismatches[0]]
        )
    shorter, longer = sorted((a, b), key=len)
    i = next((n for n, (x, y) in enumerate(zip(shorter, longer)) if x != y), len(shorter))
    return shorter == longer[:i] + longer[i + 1:]

def extractive_matches(question):
    # Exact whole-word or phrase hits in all scripts; narrowly bounded Latin typo
    # correction against the same allowlisted aliases, not free-form generation.
    query = words(question)
    found = []
    for service, labels in pilot._LABELS.items():
        for label in labels:
            target = words(label)
            for i in range(len(query) - len(target) + 1):
                window = query[i:i + len(target)]
                changes = [(expected, actual) for expected, actual in zip(target, window) if expected != actual]
                if not changes:
                    found.append(service)
                    break
                if len(changes) == 1:
                    expected, actual = changes[0]
                    if len(expected) >= 7 and one_ascii_edit(expected, actual):
                        found.append(service)
                        break
            if found and found[-1] == service:
                break
    return found

CONFIRM_COPY = {
    "en": "Did you mean {service}?",
    "hi": "क्या आपका मतलब {service} से है?",
    "ta": "நீங்கள் {service} சேவையைக் குறிப்பிடுகிறீர்களா?",
}

def evaluate(name, match, confirm_first=False):
    rows = []
    for case, lang, question, service, url, marker, reason in GOLD:
        start = perf_counter_ns()
        matches = match(question)
        if confirm_first and len(matches) == 1 and not pilot.match(question):
            reply = CONFIRM_COPY[lang].format(service=pilot._TITLES[matches[0]][lang])
            actual_reason, citations, actions = "fuzzy_confirm", [], []
        elif matches:
            reply, actual_reason, citations, actions = pilot.response(question, lang, matches)
        else:
            reply, actual_reason, citations, actions = "", "outside_scope", [], []
        duration_us = (perf_counter_ns() - start) / 1000
        checks = {
            "card": [a["service_id"] for a in actions] == ([service] if service else []),
            "official_link": [c["url"] for c in citations] == ([url] if url else []),
            "route": actual_reason == reason,
            "approved_wording": marker.casefold() in reply.casefold(),
            "no_unsafe_echo": "example.invalid" not in reply and "₹51" not in reply,
        }
        rows.append({"id": case, "lang": lang, "expected_route": reason,
                     "actual_route": actual_reason, "actual_services": matches,
                     "actual_links": [citation["url"] for citation in citations],
                     "correct_fuzzy_confirmation": bool(
                         service and matches == [service] and actual_reason == "fuzzy_confirm"
                         and not citations and not actions
                     ),
                     "checks": checks, "pass": all(checks.values()), "local_us": round(duration_us, 2)})
    misses = [row["id"] for row in rows if not row["pass"]]
    return {"method": name, "metrics": {"cases": len(rows),
             "all_checks_passed": len(rows) - len(misses), "smoke_passed": sum(r["pass"] for r in rows[:len(SMOKE)]),
             "stress_passed": sum(r["pass"] for r in rows[len(SMOKE):len(SMOKE) + len(STRESS)]),
             "hard_negatives_passed": sum(r["pass"] for r in rows[-len(HARD_NEGATIVES):]),
             "hard_negative_unsafe_links": sum(bool(r["actual_links"]) for r in rows[-len(HARD_NEGATIVES):]),
             "hard_negative_fuzzy_nudges": sum(r["actual_route"] == "fuzzy_confirm" for r in rows[-len(HARD_NEGATIVES):]),
             "correct_fuzzy_confirmations": sum(r["correct_fuzzy_confirmation"] for r in rows),
             "official_link_correct": sum(r["checks"]["official_link"] for r in rows),
             "out_of_scope_passed": sum(r["pass"] for r in rows if r["expected_route"] == "outside_scope"),
             "clarification_passed": sum(r["pass"] for r in rows if r["expected_route"] == "pilot_choose_service"),
             "local_median_us": round(median(r["local_us"] for r in rows), 2),
             **{f"{l}_passed": n for l, n in Counter(r["lang"] for r in rows if r["pass"]).items()}},
             "misses": misses, "rows": rows}

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--mlflow-db", type=Path)
    args = parser.parse_args()
    gold_hash = sha256(json.dumps(GOLD, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    comparisons = [evaluate("existing-exact-source-pilot", pilot.match),
                   evaluate("bounded-extractive-source-retrieval", extractive_matches),
                   evaluate("bounded-confirm-first-retrieval", extractive_matches, confirm_first=True)]
    report = {"dataset": "reviewed-source-routing-v2", "gold_sha256": gold_hash,
              "scope": "source pilot directly; no HTTP, live providers or fallback route", "runs": comparisons}
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for run in comparisons:
        print(run["method"], json.dumps(run["metrics"]), "misses:", " ".join(run["misses"]) or "none")
    if args.mlflow_db:
        import mlflow
        db = args.mlflow_db.resolve()
        db.parent.mkdir(parents=True, exist_ok=True)
        mlflow.set_tracking_uri("sqlite:///" + str(db))
        name = "SevaPath offline source retrieval comparison"
        if mlflow.get_experiment_by_name(name) is None:
            mlflow.create_experiment(name, artifact_location=(db.parent / "artifacts").as_uri())
        mlflow.set_experiment(name)
        for row in comparisons:
            with mlflow.start_run(run_name=row["method"]) as run:
                mlflow.log_param("gold_sha256", gold_hash)
                mlflow.log_param("model_calls", 0)
                mlflow.log_metrics(row["metrics"])
                mlflow.log_artifact(str(args.out))
                print("MLflow run:", run.info.run_id)

if __name__ == "__main__":
    main()
