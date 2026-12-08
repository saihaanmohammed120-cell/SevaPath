"""Exercise the actual local built UI backed by the pilot API."""
import os
from playwright.sync_api import sync_playwright, expect

SARATHI = "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do"
PASSPORT = "https://www.passportindia.gov.in/psp/FaqApplicationForm"

def check(browser, locale, viewport, question, label, dest):
    page = browser.new_page(viewport=viewport, locale=locale)
    page.goto(f"http://127.0.0.1:3000/?lang={locale}", wait_until="domcontentloaded")
    page.get_by_test_id("copilot-toggle").click()
    panel = page.get_by_test_id("copilot-panel")
    panel.get_by_role("textbox").fill(question)
    panel.get_by_role("button", name="Send", exact=True).click()
    citation = panel.get_by_test_id("copilot-official-sources")
    expect(citation).to_be_visible(timeout=15000)
    expect(citation.get_by_text(label, exact=True)).to_be_visible()
    expect(citation.get_by_role("link")).to_have_attribute("href", dest)
    expect(citation.get_by_role("link")).to_have_attribute("rel", "noopener noreferrer")
    expect(citation.locator("time")).to_have_attribute("datetime", "2026-12-06")
    assert citation.bounding_box()["width"] <= viewport["width"]
    page.close()

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("SEVAPATH_BROWSER_BINARY"), args=["--no-sandbox"])
        check(browser, "en", {"width": 1440, "height": 900}, "How do I start a passport application?", "Official source", PASSPORT)
        check(browser, "hi", {"width": 390, "height": 844}, "Driving Licence कहाँ से शुरू करूँ?", "आधिकारिक स्रोत", SARATHI)
        check(browser, "ta", {"width": 360, "height": 800}, "ஓட்டுநர் உரிமம் கட்டணம் என்ன?", "அதிகாரப்பூர்வ மூலம்", SARATHI)
        browser.close()
    print("3 browser checks passed: English desktop, Hindi and Tamil mobile.")
