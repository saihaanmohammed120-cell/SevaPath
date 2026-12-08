"""Copilot endpoint — intent → retrieval → clarification → guidance."""
from __future__ import annotations

import unicodedata
import uuid
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
import time

from services import registry, source_pilot
from ai.provider import complete
from ai.prompts import SYSTEM_PROMPT, build_user_prompt

router = APIRouter(prefix="/copilot", tags=["copilot"])


_PASSPORT_SERVICE_ID = "IN-CENTRAL-MEA-PASSPORT-APPLICATION"
_PASSPORT_CLARIFICATIONS = {
    "upload": {
        "en": "Uploading a file to SevaPath does not authenticate it with the government.",
        "hi": "SevaPath पर फ़ाइल अपलोड करने से सरकार उसका सत्यापन नहीं करती।",
        "ta": "SevaPath-இல் கோப்பைப் பதிவேற்றுவதால் அது அரசால் சரிபார்க்கப்பட்டதாகாது.",
    },
    "approval": {
        "en": "SevaPath cannot guarantee passport approval or an approval date.",
        "hi": "SevaPath पासपोर्ट की मंज़ूरी या उसकी तारीख़ की गारंटी नहीं दे सकता।",
        "ta": "கடவுச்சீட்டு அனுமதியையோ அது கிடைக்கும் தேதியையோ SevaPath உறுதியளிக்க முடியாது.",
    },
}
_PASSPORT_STATUS = {
    "en": "Use the official Passport Seva portal for application status or verification.",
    "hi": "आवेदन की स्थिति या सत्यापन के लिए आधिकारिक Passport Seva पोर्टल देखें।",
    "ta": "விண்ணப்ப நிலை அல்லது சரிபார்ப்புக்கு அதிகாரப்பூர்வ Passport Seva தளத்தைப் பார்க்கவும்.",
}


def _passport_clarification(query: str, language: str) -> str | None:
    """Answer explicit passport assurances without an AI call."""
    clarifications = []
    upload = ("upload", "अपलोड", "பதிவேற்ற")
    verification = ("authenticat", "verif", "प्रमाणित", "सत्याप", "சரிபார்க்க", "அங்கீகார")
    guarantee = ("guarant", "गारंटी", "உத்தரவாத", "உறுதி")
    approval = ("approv", "मंज़ूरी", "मंजूरी", "स्वीकृति", "अनुमोदन", "அனுமதி", "ஒப்புதல்")
    if any(term in query for term in upload) and any(term in query for term in verification):
        clarifications.append(_PASSPORT_CLARIFICATIONS["upload"][language])
    if any(term in query for term in guarantee) and any(term in query for term in approval):
        clarifications.append(_PASSPORT_CLARIFICATIONS["approval"][language])
    if not clarifications:
        return None
    return " ".join([*clarifications, _PASSPORT_STATUS[language]])


def _search_phrase(text: str) -> str:
    """Normalize punctuation while retaining marks in Hindi and Tamil."""
    return " ".join("".join(
        char if unicodedata.category(char)[0] in "LMN" else " "
        for char in unicodedata.normalize("NFKC", text).casefold()
    ).split())


def _grounded_matches(query: str, candidates: list[dict]) -> list[dict]:
    """Require a whole catalog name or alias, not broad description hits."""
    phrase = _search_phrase(query)
    padded = f" {phrase} "
    matches = []
    for candidate in candidates:
        record = registry.get_by_id(candidate["id"])
        if record is None:
            continue
        labels = (*record.identity.values(), *record.aliases)
        if any(
            label and (label == phrase or (len(label) >= 3 and f" {label} " in padded))
            for name in labels if isinstance(name, str)
            for label in (_search_phrase(name),)
        ):
            matches.append(candidate)
    return matches


class CopilotMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=2000)


class CopilotRequest(BaseModel):
    message: str = Field(..., max_length=1000)
    session_id: Optional[str] = Field(None, max_length=100)
    language: Optional[str] = Field("en", max_length=10)
    history: Optional[List[CopilotMessage]] = Field(None, max_length=20)


# --- Lightweight In-Memory Rate Limiter ---
# This is sufficient for v1/single-instance deployments to prevent basic scraping.
_rate_limits = {}

def check_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    
    # Cleanup old entries every ~100 requests to prevent memory growth
    if len(_rate_limits) > 10000:
        stale = [k for k, v in _rate_limits.items() if now - v["last_request"] > 60]
        for k in stale:
            del _rate_limits[k]
            
    record = _rate_limits.setdefault(client_ip, {"tokens": 10, "last_request": now})
    
    # Refill 1 token every 2 seconds
    elapsed = now - record["last_request"]
    record["tokens"] = min(10, record["tokens"] + (elapsed * 0.5))
    record["last_request"] = now
    
    if record["tokens"] < 1:
        raise HTTPException(status_code=429, detail="Too many requests")
    
    record["tokens"] -= 1
# ------------------------------------------



@router.post("")
async def copilot(req: CopilotRequest, request: Request):
    check_rate_limit(request)
    """Single orchestrated pipeline (intent→retrieval→clarification→guidance).

    Deliberately implemented as one call — spec: 'Do NOT create
    unnecessary separate LLM calls simply to claim multi-agent AI.'
    The architecture is expandable so each stage can later become an
    independent agent if scale requires it.
    """
    session_id = req.session_id or str(uuid.uuid4())

    # 1. Retrieval (deterministic keyword + alias) — TEST_ONLY fixtures
    # are excluded from Copilot retrieval so the assistant never
    # recommends demo services in normal use.
    retrieved = registry.search(req.message, include_test=False)

    # 2. Language directive
    lang_map = {"en": "English", "hi": "Hindi", "ta": "Tamil"}
    user_lang = (req.language or "en").lower()
    if user_lang not in lang_map:
        user_lang = "en"
    lang_name = lang_map[user_lang]
    pilot_matches = source_pilot.match(req.message)
    if pilot_matches:
        clarification = (_passport_clarification(req.message.casefold(), user_lang)
                         if pilot_matches == [_PASSPORT_SERVICE_ID] else None)
        reply, reason, sources, cards = source_pilot.response(req.message, user_lang, pilot_matches, clarification)
        return {
            "session_id": session_id,
            "reply": reply,
            "provider_used": "deterministic",
            "model_used": "official_source_pilot",
            "reason": reason,
            "official_sources": sources,
            "suggested_actions": cards,
            "retrieved_services": [item for item in retrieved if item["id"] in {c["service_id"] for c in cards}],
            "safety_notice": "SevaPath is a guide, not a government authority.",
        }

    system = (
        SYSTEM_PROMPT
        + f"\n\nRespond in {lang_name} unless the citizen explicitly asks otherwise."
    )

    # 3. Deterministic Interception for exact matches (save Gemini quota)
    # Only match against production verified services (include_test=False above).
    # If the user exactly typed a service's canonical name, short label, or alias.
    q_lower = req.message.lower().strip()
    exact_match = None
    
    strong_keywords = {"aadhaar", "passport", "voter", "digilocker", "pan", "licence", "uan", "epf"}
    q_words = set([w.strip("?") for w in q_lower.split() if len(w) > 2])

    for r in retrieved:
        if r.get("is_test_fixture", False):
            continue
            
        canonical = r.get("canonical_name", "").lower()
        short = r.get("short_label", "").lower()
        aliases = [a.lower() for a in r.get("aliases", []) if a]
        targets = [canonical, short] + aliases
        
        match_found = False
        for target in targets:
            if target in q_lower:
                match_found = True
                break
                
            t_words = set([w for w in target.split() if len(w) > 2])
            
            # If all words of an alias are in the query
            if t_words and t_words.issubset(q_words):
                match_found = True
                break
                
            # If query is short, subset of an alias, and contains a strong keyword
            if len(q_words) > 0 and len(q_words) <= 3 and q_words.issubset(t_words):
                if q_words.intersection(strong_keywords):
                    match_found = True
                    break

        if match_found:
            exact_match = r
            break

    clarification = None
    if exact_match and exact_match["id"] == _PASSPORT_SERVICE_ID:
        clarification = _passport_clarification(q_lower, user_lang)

    if clarification:
        result = {
            "text": clarification,
            "provider_used": "deterministic",
            "model_used": "local_registry",
            "reason": "passport_clarification",
        }
    elif exact_match:
        # Avoid the LLM entirely
        locales = {
            "en": (
                f"SevaPath found the verified service:\n"
                f"**{exact_match.get('short_label')}**\n\n"
                f"Official service:\n"
                f"{exact_match.get('canonical_name')}\n\n"
                f"{exact_match.get('description')}\n\n"
                f"You can start the SevaPath journey to check eligibility, documents, procedure, and the official application."
            ),
            "hi": (
                f"SevaPath को यह सत्यापित सेवा मिली है:\n"
                f"**{exact_match.get('short_label')}**\n\n"
                f"आधिकारिक सेवा:\n"
                f"{exact_match.get('canonical_name')}\n\n"
                f"{exact_match.get('description')}\n\n"
                f"पात्रता, दस्तावेज़, प्रक्रिया और आधिकारिक आवेदन की जांच करने के लिए आप SevaPath यात्रा शुरू कर सकते हैं।"
            ),
            "ta": (
                f"SevaPath இந்த சரிபார்க்கப்பட்ட சேவையை கண்டறிந்துள்ளது:\n"
                f"**{exact_match.get('short_label')}**\n\n"
                f"அதிகாரப்பூர்வ சேவை:\n"
                f"{exact_match.get('canonical_name')}\n\n"
                f"{exact_match.get('description')}\n\n"
                f"தகுதி, ஆவணங்கள், நடைமுறை மற்றும் அதிகாரப்பூர்வ விண்ணப்பத்தை சரிபார்க்க நீங்கள் SevaPath பயணத்தை தொடங்கலாம்."
            )
        }
        reply = locales[user_lang]
        
        result = {
            "text": reply,
            "provider_used": "deterministic",
            "model_used": "local_registry",
            "reason": "exact_match"
        }
    else:
        # Broad retrieval is not enough to claim a service matches the request.
        # Give the provider and fallback cards only explicitly named matches.
        retrieved = _grounded_matches(req.message, retrieved)
        user_prompt = build_user_prompt(req.message, retrieved)
        try:
            result = await complete(system, user_prompt, session_id=session_id)
            if result.get("reason") in ["auth_failure", "rate_limit", "network_error", "provider_error"]:
                # The AI provider failed gracefully (e.g. rate limit, unavailable).
                # Check if we can provide a deterministic fallback.
                if retrieved:
                    fallback_text = (
                        "The AI guide is currently unavailable, but these verified "
                        "services match your request:\n\n"
                    )
                    for r in retrieved[:3]:
                        fallback_text += f"- **{r['short_label']}**: {r['description']}\n\n"
                    
                    result = {
                        "text": fallback_text.strip(),
                        "provider_used": "deterministic_fallback",
                        "model_used": "local_registry",
                        "reason": result.get("reason")
                    }
        except ValueError as e:
            if "HTTP" in str(e) or "provider" in str(e).lower():
                raise HTTPException(status_code=502, detail="Provider unavailable")
            raise

    # 4. Keep the first UI action aligned with the service in the reply.
    # Clarifications do not need unrelated cards from broad retrieval.
    ranked = retrieved
    if exact_match:
        ranked = [exact_match]
        if not clarification:
            ranked.extend(r for r in retrieved if r["id"] != exact_match["id"])
    suggestions = []
    for r in ranked[:3]:
        suggestions.append({
            "type": "open_service",
            "label": f"Open: {r['short_label']}",
            "service_id": r["id"],
            "is_test_fixture": r.get("is_test_fixture", False),
        })

    return {
        "session_id": session_id,
        "reply": result["text"],
        "provider_used": result["provider_used"],
        "model_used": result["model_used"],
        "reason": result.get("reason", "unknown"),
        "retrieved_services": retrieved,
        "suggested_actions": suggestions,
        "safety_notice": (
            "SevaPath is a guide, not a government authority. "
            "AI answers may be incomplete — always confirm with an "
            "official source before acting."
        ),
    }
