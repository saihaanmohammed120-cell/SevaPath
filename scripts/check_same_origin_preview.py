"""Verify the protected preview path locally, blocking all external requests."""
import os
from playwright.sync_api import sync_playwright, expect
from check_source_pilot_browser import PASSPORT, SARATHI

cases = [
 ("en",1440,900,"I need to apply for a passport","Official source",PASSPORT),
 ("hi",390,844,"ड्राइविंग लाइसेंस की फीस बताइये","आधिकारिक स्रोत",SARATHI),
 ("ta",360,800,"ஓட்டுநர் உரிமம் கட்டணம் என்ன?","அதிகாரப்பூர்வ மூலம்",SARATHI),
]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("SEVAPATH_BROWSER_BINARY"),args=["--no-sandbox"])
    for lang,width,height,question,label,source in cases:
        page = browser.new_page(viewport={"width":width,"height":height})
        copilot_hosts = []
        def rout(route):
            url = route.request.url
            is_local = url.startswith("http://127.0.0.1:3000/")
            if "/api/copilot" in url:
                copilot_hosts.append(url)
            route.continue_() if is_local else route.abort()
        page.route("**/*", rout)
        page.goto("http://127.0.0.1:3000/?lang="+lang, wait_until="domcontentloaded")
        page.get_by_role("button",name="Open SevaPath Guide").click()
        panel = page.get_by_role("dialog",name="SevaPath Guide")
        panel.get_by_role("textbox").fill(question)
        panel.get_by_role("button",name="Send",exact=True).click()
        source_group = panel.get_by_test_id("copilot-official-sources")
        expect(source_group.get_by_text(label,exact=True)).to_be_visible()
        expect(source_group.get_by_role("link")).to_have_attribute("href",source)
        assert len(copilot_hosts) == 1 and copilot_hosts[0].startswith("http://127.0.0.1:3000/api/copilot"), copilot_hosts
        page.close()
    browser.close()
print("3 browser checks passed: same-origin only, English desktop and Hindi/Tamil mobile.")
