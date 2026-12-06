"""Browser regression for the public homepage checklist, with the API blocked.

Build frontend, then serve frontend/build on localhost:4173.
Set SEVAPATH_BROWSER_BINARY if using a system Chromium binary.
"""
import os
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:4173"
PASSPORT = "https://www.passportindia.gov.in/psp/FaqApplicationForm"
SARATHI = "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do"
CAS = [
    ("en", 1440, "Application checklists", "1 of 3 steps checked"),
    ("hi", 390, "आवेदन की तैयारी की सूचियाँ", "3 में से 1 चरण पूरे"),
    ("ta", 320, "விண்ணப்பத் தயாரிப்புப் பட்டியல்கள்", "3 இல் 1 படிகள் முடிந்தன"),
]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("SEVAPATH_BROWSER_BINARY"), args=["--no-sandbox"])
    for lang, width, title, progress in CAS:
        page = b.new_page(viewport={"width": width, "height": 840}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(BASE + "/") else route.abort())
        page.goto(f"{BASE}/?lang={lang}", wait_until="domcontentloaded")
        jump = page.get_by_test_id("checklist-jump")
        jump.focus()
        jump.press("Enter")
        expect(page.get_by_role("region", name=title)).to_be_visible()
        assert page.url.endswith("#application-checklists"), page.url
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        passport = page.get_by_test_id("checklist-service-passport")
        driving = page.get_by_test_id("checklist-service-driving")
        source = page.get_by_test_id("checklist-official-source")
        step = page.get_by_test_id("checklist-step-0")
        expect(passport).to_be_checked()
        expect(source).to_have_attribute("href", PASSPORT)
        expect(source).to_have_attribute("rel", "noopener noreferrer")
        expect(page.get_by_test_id("checklist-checked-on")).to_have_attribute("datetime", "2026-12-06")
        passport.focus()
        passport.press("ArrowRight")
        expect(driving).to_be_checked()
        expect(source).to_have_attribute("href", SARATHI)
        step.focus()
        step.press("Space")
        expect(step).to_be_checked()
        expect(page.get_by_test_id("checklist-progress")).to_have_text(progress)
        page.reload(wait_until="domcontentloaded")
        expect(passport).to_be_checked()
        expect(step).not_to_be_checked()
        passport.press("ArrowRight")
        expect(step).to_be_checked()
        clear = page.get_by_test_id("checklist-clear")
        clear.press("Enter")
        expect(step).not_to_be_checked()
        expect(clear).to_be_focused()
        axe = os.getenv("SEVAPATH_AXE_PATH")
        if axe:
            page.add_script_tag(path=axe)
            violations = page.evaluate("""async () => (await axe.run('#application-checklists',
                { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] } })).violations.map(v => v.id)""")
            assert not violations, violations
        assert not errors, errors
        print(f"PASS {lang}, {width}px: keyboard, layout, sources, progress, persistence, clear", flush=True)
        page.close()
    b.close()
