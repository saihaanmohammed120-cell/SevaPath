"""Run against a locally served preview build; requires Playwright + Chromium."""
import os
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:4180"
CASES = [
    ("en", 1440, "What documents do I need?", "Can I get my passport tomorrow?"),
    ("hi", 390, "कौन से दस्तावेज़ चाहिए?", "क्या मेरा पासपोर्ट कल मिल जाएगा?"),
    ("ta", 320, "என்ன ஆவணங்கள் தேவை?", "என் கடவுச்சீட்டு நாளை கிடைக்குமா?"),
]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("SEVAPATH_BROWSER_BINARY"), args=["--no-sandbox"])
    for lang, width, unclear, unsupported in CASES:
        page = browser.new_page(viewport={"width": width, "height": 840}, reduced_motion="reduce")
        errors = []
        writes = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(BASE + "/") else route.abort())
        page.on("request", lambda request: writes.append(request.url) if request.method != "GET" else None)
        page.goto(f"{BASE}/?source-guide=preview&lang={lang}", wait_until="domcontentloaded")
        page.clock.set_fixed_time(datetime(2026, 12, 13, tzinfo=timezone.utc))
        question = page.locator("#source-guide-question")
        submit = page.locator('form:has(#source-guide-question) button[type="submit"]')
        section = page.locator('section:has(#source-guide-question)')
        expect(question).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        question.fill(unclear)
        submit.press("Enter")
        expect(section.locator('button[type="button"]')).to_have_count(2)
        expect(section.locator('a[target="_blank"]')).to_have_count(0)
        section.locator('button[type="button"]').nth(1).press("Enter")
        official = section.locator('a[target="_blank"]')
        expect(official).to_have_attribute("href", "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do")
        expect(section.locator("time")).to_have_attribute("datetime", "2026-12-06")
        expect(page.get_by_test_id("source-guide-status")).to_be_focused()
        question.fill(unsupported)
        expect(official).to_have_count(0)
        submit.press("Enter")
        expect(official).to_have_count(0)
        expect(section.locator('button[type="button"]')).to_have_count(0)
        assert not writes and not errors, (writes,errors)
        section.locator('a[href="/"]').click()
        expect(question).to_have_count(0)
        expect(page.get_by_test_id("checklist-jump")).to_be_visible()
        print(f"PASS {lang} {width}px: keyboard, clarification, source, abstention, unchanged homepage", flush=True)
        page.close()
    browser.close()
