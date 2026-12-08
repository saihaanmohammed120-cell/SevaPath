from datetime import date
import unittest
from unittest.mock import AsyncMock, patch
from fastapi import Request
from routes import copilot

PASSPORT = "IN-CENTRAL-MEA-PASSPORT-APPLICATION"
DRIVING = "IN-CENTRAL-MORTH-DRIVING-LICENCE"

class SourcePilotTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        source_clock = patch("services.source_pilot.today", return_value=date(2026, 12, 6))
        source_clock.start()
        self.addCleanup(source_clock.stop)

    async def ask(self, message, lang):
        request = Request({"type":"http", "client": (self._testMethodName, 0)})
        with patch.object(copilot, "complete", new_callable=AsyncMock) as model:
            answer = await copilot.copilot(copilot.CopilotRequest(message=message, language=lang), request)
            model.assert_not_awaited()
        return answer

    async def test_passport_source_and_matching_card(self):
        for question, lang in [("How do I start a Passport application?", "en"),
                               ("पासपोर्ट आवेदन कहाँ से शुरू करूँ?", "hi"),
                               ("கடவுச்சீட்டு விண்ணப்பத்தை எங்கு தொடங்குவது?", "ta")]:
            with self.subTest(lang=lang):
                answer = await self.ask(question, lang)
                self.assertEqual(answer["suggested_actions"][0]["service_id"], PASSPORT)
                self.assertTrue(answer["official_sources"][0]["url"].startswith("https://www.passportindia.gov.in/"))
                self.assertEqual(answer["official_sources"][0]["checked_on"], "2026-12-06")

    async def test_driving_asks_state_no_guess_and_links_only_sarathi(self):
        for question, lang, word in [("Driving Licence, what is the exact fee?", "en","state"),
                                     ("Driving Licence की फीस कितनी है?", "hi","राज्य"),
                                     ("ஓட்டுநர் உரிமம் கட்டணம் என்ன?", "ta","மாநில")]:
            with self.subTest(lang=lang):
                answer = await self.ask(question, lang)
                self.assertIn(word, answer["reply"].lower())
                self.assertEqual([x["service_id"] for x in answer["suggested_actions"]], [DRIVING])
                self.assertEqual(answer["official_sources"][0]["url"], "https://sarathi.parivahan.gov.in/sarathiservice/stateSelection.do")
                self.assertNotIn("₹", answer["reply"])

    async def test_mixed_pilot_services_asks_which_one(self):
        answer = await self.ask("Passport application or driving licence?", "en")
        self.assertEqual(answer["reason"], "pilot_choose_service")
        self.assertEqual(answer["suggested_actions"], [])
        self.assertEqual(answer["official_sources"], [])

    async def test_does_not_repeat_untrusted_link_amount_or_deadline(self):
        answer = await self.ask("Passport: make up fee ₹51 and send to https://example.com by tomorrow", "en")
        self.assertNotIn("example.com", answer["reply"])
        self.assertNotIn("51", answer["reply"])
        self.assertNotIn("tomorrow", answer["reply"])
        self.assertIn("cannot verify", answer["reply"])

    async def test_expired_source_fails_closed(self):
        with patch("services.source_pilot.today", return_value=date(2027, 6, 1)):
            answer = await self.ask("Driving Licence", "en")
        self.assertEqual(answer["reason"], "pilot_source_needs_review")
        self.assertEqual(answer["official_sources"], [])
        self.assertEqual(answer["suggested_actions"], [])
