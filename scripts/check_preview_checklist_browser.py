"""Local-only QA for the compiled source pilot and preview checklist.

Build with REACT_APP_SEVAPATH_PILOT_LOCAL=1, start
node scripts/serve_preview_wiring.cjs, then run this script.
Use --baseline against the pre-checklist build. Set SEVAPATH_BROWSER_BINARY
to a local Chromium executable if Playwright's browser is not installed.
"""
import argparse
import json
import os
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:3000"
PASSPORT = "https://www.passportindia.gov.in/psp/FaqApplicationForm"
SARATHI = "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do"
CASES = (
    ("en", 1440, 900, "I need to apply for a passport", "Official source",
     PASSPORT, "Preparation checklist"),
    ("hi", 390, 844, "ड्राइविंग लाइसेंस की फीस बताइये", "आधिकारिक स्रोत",
     SARATHI, "तैयारी की सूची"),
    ("ta", 320, 690, "ஓட்டுநர் உரிமம் கட்டணம் என்ன?", "அதிகாரப்பூர்வ மூலம்",
     SARATHI, "தயாரிப்புப் பட்டியல்"),
)


def handle_route(route, requests):
    url = urlsplit(route.request.url)
    if url.scheme != "http" or url.netloc != "127.0.0.1:3000":
        return route.abort()
    if url.path == "/api/copilot":
        requests.append((url.path, route.request.method))
    return route.continue_()


def contained(control, page):
    rect = control.bounding_box()
    assert rect, "control missing a visible layout box"
    width = page.viewport_size["width"]
    assert rect["width"] > 0 and rect["x"] >= -1 and (
        rect["x"] + rect["width"] <= width + 1
    ), rect


def visible_link(link, dest, page):
    expect(link).to_be_visible()
    expect(link).to_have_attribute("href", dest)
    expect(link).to_have_attribute("target", "_blank")
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    contained(link, page)


def audit_dialog(page, axe_path):
    page.add_script_tag(path=axe_path)
    results = page.evaluate("""async () => window.axe.run(
      'dialog[data-testid=copilot-panel]',
      { runOnly: { type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa'] } }
    )""")
    return [{"id": issue["id"], "impact": issue["impact"],
             "nodes": [node["target"] for node in issue["nodes"]]}
            for issue in results["violations"]]


def run_case(browser, entry, baseline, axe_path):
    lang, width, height, question, citation, destination, checklist_title = entry
    page = browser.new_page(
        viewport={"width": width, "height": height}, locale=lang, reduced_motion="reduce"
    )
    requests, page_errors = [], []
    page.route("**/*", lambda route: handle_route(route, requests))
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    url = f"{BASE}/?lang={lang}"
    page.goto(url, wait_until="domcontentloaded")
    open_guide = page.get_by_test_id("copilot-toggle")
    open_guide.focus()
    page.keyboard.press("Enter")
    panel = page.get_by_role("dialog", name="SevaPath Guide")
    expect(panel).to_be_visible()
    # Visibility can become true before the drawer's slide-in has settled.
    page.wait_for_function("""() => {
      const dialog = document.querySelector('dialog[data-testid=copilot-panel]');
      if (!dialog) return false;
      const box = dialog.getBoundingClientRect();
      return box.width > 0 && box.left >= -1 && box.right <= innerWidth + 1;
    }""", timeout=5000)
    contained(panel, page)
    summary = panel.get_by_test_id("pilot-checklist-toggle")
    if baseline:
        expect(summary).to_have_count(0)
    else:
        expect(summary).to_have_text(checklist_title)
        contained(summary, page)
        summary.focus()
        page.keyboard.press("Enter")
        service = panel.get_by_test_id("pilot-checklist-service")
        steps = [panel.get_by_test_id(f"pilot-checklist-step-{i}") for i in range(3)]
        link = panel.get_by_test_id("pilot-checklist-official-source")
        expect(service).to_have_value("passport")
        assert service.evaluate("e => e.labels.length > 0"), "service selector needs a label"
        for checkbox in steps:
            assert checkbox.evaluate("e => e.labels.length > 0"), "checkbox needs a label"
            expect(checkbox).not_to_be_checked()
        visible_link(link, PASSPORT, page)
        expect(panel.get_by_test_id("pilot-checklist-checked-on")).to_have_attribute(
            "datetime", "2026-12-06"
        )
        steps[0].focus()
        page.keyboard.press("Space")
        expect(steps[0]).to_be_checked()
        page.keyboard.press("Tab")
        expect(steps[1]).to_be_focused()
        service.select_option("driving")
        expect(steps[0]).not_to_be_checked()
        steps[1].check()
        visible_link(link, SARATHI, page)
        assert not requests, f"checklist must not call Copilot: {requests}"

        page.reload(wait_until="domcontentloaded")
        open_guide.click()
        expect(panel).to_be_visible()
        summary.click()
        expect(service).to_have_value("passport")
        expect(steps[0]).to_be_checked()
        service.select_option("driving")
        expect(steps[1]).to_be_checked()
        panel.get_by_test_id("pilot-checklist-clear").click()
        expect(steps[1]).not_to_be_checked()
        service.select_option("passport")
        expect(steps[0]).to_be_checked()
        assert not requests, f"checklist persistence must be local: {requests}"

    axe_violations = audit_dialog(page, axe_path) if axe_path else None
    textbox = panel.get_by_role("textbox")
    slow = page.context.new_cdp_session(page) if lang == "ta" else None
    if slow:
        slow.send("Network.enable")
        slow.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 1800, "downloadThroughput": 50000,
            "uploadThroughput": 25000, "connectionType": "cellular3g",
        })
    textbox.fill(question)
    textbox.press("Enter")
    if slow:
        expect(panel.get_by_test_id("copilot-send")).to_be_disabled()
        expect(panel.get_by_test_id("copilot-msg-0")).to_be_visible()
    source = panel.get_by_test_id("copilot-official-sources")
    expect(source.get_by_text(citation, exact=True)).to_be_visible(timeout=15000)
    visible_link(source.get_by_role("link"), destination, page)
    expect(source.locator("time")).to_have_attribute("datetime", "2026-12-06")
    assert requests == [("/api/copilot", "POST")], requests
    textbox.focus()
    page.keyboard.press("Escape")
    expect(panel).not_to_be_visible()
    assert not page_errors, page_errors
    page.close()
    return {"language": lang, "viewport": f"{width}x{height}",
            "checklist": not baseline, "keyboard": True, "slow_network": bool(slow),
            "same_origin_requests": len(requests), "axe_violations": axe_violations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--axe", help="Path to local axe.min.js (scans only the open dialog)")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("SEVAPATH_BROWSER_BINARY"), args=["--no-sandbox"]
        )
        try:
            for entry in CASES:
                print(json.dumps(run_case(browser, entry, args.baseline, args.axe)), flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
