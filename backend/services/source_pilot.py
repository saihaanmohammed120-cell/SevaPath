"""Small, source-reviewed Copilot knowledge base (no runtime web or model calls)."""
from datetime import date, datetime, timezone
import re
import unicodedata

PASSPORT = "IN-CENTRAL-MEA-PASSPORT-APPLICATION"
DRIVING = "IN-CENTRAL-MORTH-DRIVING-LICENCE"
CHECKED = date(2026, 12, 6)
MAX_AGE_DAYS = 90

_LABELS = {
    PASSPORT: ("passport", "passport application", "पासपोर्ट", "கடவுச்சீட்டு", "பாஸ்போர்ட்"),
    DRIVING: ("driving licence", "driving license", "driver licence", "driver license",
              "driver s licence", "driver s license", "learner licence", "learner license",
              "learner s licence", "learner s license", "ड्राइविंग लाइसेंस", "ड्राइविंग लाइसेन्स",
              "वाहन चालक लाइसेंस", "ஓட்டுநர் உரிமம்", "டிரைவிங் லைசென்ஸ்"),
}
_SOURCES = {
    PASSPORT: ("Passport Seva · Ministry of External Affairs", "https://www.passportindia.gov.in/psp/FaqApplicationForm"),
    DRIVING: ("Sarathi · Ministry of Road Transport and Highways", "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do"),
}
_TITLES = {
    PASSPORT: {"en": "Passport Application", "hi": "पासपोर्ट आवेदन", "ta": "கடவுச்சீட்டு விண்ணப்பம்"},
    DRIVING: {"en": "Driving Licence", "hi": "Driving Licence (ड्राइविंग लाइसेंस)", "ta": "ஓட்டுநர் உரிமம்"},
}
_COPY = {
    "passport_start": (
        "Passport Seva separates first-time ordinary passport applications from re-issues. If you previously held an ordinary passport, check the re-issue guidance. For your document list, use the official Document Advisor.",
        "Passport Seva में पहली बार साधारण पासपोर्ट का आवेदन और दोबारा जारी कराने का आवेदन अलग हैं। यदि आपके पास पहले साधारण पासपोर्ट था, तो दोबारा जारी कराने के निर्देश देखें। दस्तावेज़ों की सूची के लिए आधिकारिक Document Advisor देखें।",
        "முதல் முறையாகச் சாதாரண கடவுச்சீட்டுக்கு விண்ணப்பிப்பதையும், மீண்டும் வழங்கக் கோருவதையும் Passport Seva தனித்தனியாகக் கையாள்கிறது. முன்பு சாதாரண கடவுச்சீட்டு இருந்தால், மீண்டும் வழங்குவதற்கான வழிகாட்டியைப் பாருங்கள். ஆவணப் பட்டியலுக்கு அதிகாரப்பூர்வ Document Advisor-ஐப் பயன்படுத்துங்கள்.",
    ),
    "passport_detail": (
        "I cannot verify an exact fee, date or eligibility decision for your case. Are you applying for your first ordinary passport or for a re-issue? Check the official Passport Seva guidance before acting.",
        "आपके मामले में सही शुल्क, तारीख़ या पात्रता की पुष्टि मैं नहीं कर सकता। क्या आप पहली बार साधारण पासपोर्ट के लिए आवेदन कर रहे हैं या दोबारा जारी कराने के लिए? आगे बढ़ने से पहले आधिकारिक Passport Seva निर्देश देखें।",
        "உங்கள் விண்ணப்பத்திற்கான சரியான கட்டணம், தேதி அல்லது தகுதியை என்னால் உறுதிப்படுத்த முடியாது. முதல் முறையாகச் சாதாரண கடவுச்சீட்டுக்கு விண்ணப்பிக்கிறீர்களா, அல்லது மீண்டும் வழங்கக் கோருகிறீர்களா? அதிகாரப்பூர்வ Passport Seva வழிகாட்டியைப் பாருங்கள்.",
    ),
    "driving_start": (
        "Start by selecting the state or union territory where you need the service on the official Sarathi portal. Which state or union territory and which licence service (new, learner or renewal) do you need?",
        "आधिकारिक Sarathi पोर्टल पर वह राज्य या केंद्रशासित प्रदेश चुनें जहाँ सेवा चाहिए। आपको किस राज्य या केंद्रशासित प्रदेश में कौन-सी सेवा चाहिए: नया लाइसेंस, लर्नर लाइसेंस या नवीनीकरण?",
        "அதிகாரப்பூர்வ Sarathi தளத்தில் சேவை தேவைப்படும் மாநிலம் அல்லது ஒன்றியப் பிரதேசத்தைத் தேர்ந்தெடுங்கள். எந்த மாநிலம் அல்லது ஒன்றியப் பிரதேசம்? புதிய உரிமம், பழகுநர் உரிமம் அல்லது புதுப்பித்தல் ஆகியவற்றில் எது தேவை?",
    ),
    "driving_detail": (
        "This guide does not verify exact fees, deadlines, documents or eligibility for your state and application type. Select the state or union territory and the licence service on the official Sarathi portal for the applicable instructions.",
        "यह गाइड आपके राज्य और आवेदन के प्रकार के लिए सही शुल्क, समय-सीमा, दस्तावेज़ या पात्रता की पुष्टि नहीं करता। लागू निर्देशों के लिए आधिकारिक Sarathi पोर्टल पर अपना राज्य या केंद्रशासित प्रदेश और लाइसेंस सेवा चुनें।",
        "உங்கள் மாநிலத்திற்கும் விண்ணப்ப வகைக்கும் உரிய கட்டணம், காலக்கெடு, ஆவணங்கள் அல்லது தகுதியை இந்த வழிகாட்டி உறுதிப்படுத்தவில்லை. பொருந்தும் வழிமுறைகளுக்கு அதிகாரப்பூர்வ Sarathi தளத்தில் மாநிலம் அல்லது ஒன்றியப் பிரதேசத்தையும் உரிமச் சேவையையும் தேர்ந்தெடுங்கள்.",
    ),
    "pilot_choose_service": (
        "Which service do you want help with first: Passport Application or Driving Licence?",
        "पहले किस सेवा में मदद चाहिए: पासपोर्ट आवेदन या ड्राइविंग लाइसेंस?",
        "எந்தச் சேவைக்கு முதலில் உதவி வேண்டும்: கடவுச்சீட்டு விண்ணப்பமா, ஓட்டுநர் உரிமமா?",
    ),
    "pilot_source_needs_review": (
        "The source in this guide is due for review. I cannot verify instructions for your request right now.",
        "इस गाइड के स्रोत की फिर से जाँच होनी है। अभी मैं आपके अनुरोध के निर्देशों की पुष्टि नहीं कर सकता।",
        "இந்த வழிகாட்டியின் மூலத்தை மீண்டும் சரிபார்க்க வேண்டும். இப்போது உங்கள் கோரிக்கைக்கான வழிமுறைகளை என்னால் உறுதிப்படுத்த முடியாது.",
    ),
}
_DETAIL = re.compile(
    r"\b(?:fee|fees|cost|price|deadline|days|tomorrow|guarantee|eligible|eligibility|amount|documents|approval|required|pay|status|time|timing|mandatory|minimum|maximum)\b"
    r"|[₹]|फीस|शुल्क|पात्रता|गारंटी|दस्तावेज़|समय|कब|रुपये|கட்டணம்|காலக்கெடு|தகுதி|ஆவண|நாட்கள்",
)
_LANG = {"en": 0, "hi": 1, "ta": 2}

def today():
    return datetime.now(timezone.utc).date()

def match(question):
    normalized = " ".join("".join(
        c if unicodedata.category(c)[0] in "LMN" else " "
        for c in unicodedata.normalize("NFKC", question).casefold()
    ).split())
    query = f" {normalized} "
    return [service for service, labels in _LABELS.items()
            if any(f" {label} " in query for label in labels)]

def response(question, language, matched, clarification=None):
    idx = _LANG[language]
    if len(matched) != 1:
        reason = "pilot_choose_service"
        return _COPY[reason][idx], reason, [], []
    if not 0 <= (today() - CHECKED).days <= MAX_AGE_DAYS:
        reason = "pilot_source_needs_review"
        return _COPY[reason][idx], reason, [], []

    service = matched[0]
    detail = bool(_DETAIL.search(question.casefold()))
    key = ("passport_" if service == PASSPORT else "driving_") + ("detail" if detail else "start")
    title = _TITLES[service][language]
    label, url = _SOURCES[service]
    citation = {"title": label, "url": url, "checked_on": CHECKED.isoformat(), "service_id": service}
    card = {"type": "open_service", "label": title, "service_id": service, "is_test_fixture": False}
    if clarification:
        return clarification, "passport_clarification", [citation], [card]
    reason = "exact_match" if service == PASSPORT and question.strip().casefold() == "passport application" else f"pilot_{key}"
    return f"{title}\n\n{_COPY[key][idx]}", reason, [citation], [card]
