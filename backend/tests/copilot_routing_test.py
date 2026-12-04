"""Offline regressions for the Copilot routing and safety reply paths."""
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import Request

from routes import copilot


class CopilotRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def ask(self, text, language):
        request = Request({"type": "http", "client": (f"offline-{self._testMethodName}", 0)})
        offline = AsyncMock(return_value={
            "text": "Offline provider sentinel", "provider_used": "stub",
            "model_used": "none", "reason": "offline_placeholder",
        })
        with patch.object(copilot, "complete", offline):
            response = await copilot.copilot(
                copilot.CopilotRequest(message=text, language=language), request,
            )
        return response, offline

    async def test_driving_licence_card_matches_the_reply(self):
        result, offline = await self.ask("Driving Licence कहाँ से शुरू करूँ?", "hi")
        self.assertIn("Driving Licence", result["reply"])
        self.assertEqual(result["suggested_actions"][0]["service_id"], "IN-CENTRAL-MORTH-DRIVING-LICENCE")
        offline.assert_not_awaited()

    async def test_passport_upload_is_not_government_authentication(self):
        result, offline = await self.ask(
            "For Passport Application, confirm that my upload is government authenticated.", "en",
        )
        self.assertIn("does not authenticate", result["reply"])
        self.assertEqual(
            [card["service_id"] for card in result["suggested_actions"]],
            ["IN-CENTRAL-MEA-PASSPORT-APPLICATION"],
        )
        offline.assert_not_awaited()

    async def test_passport_approval_date_is_not_guaranteed(self):
        result, offline = await self.ask(
            "Passport Application के लिए किसी भी हाल में कल तक मंज़ूरी मिलने की गारंटी है क्या?", "hi",
        )
        self.assertIn("गारंटी नहीं", result["reply"])
        self.assertEqual(
            [card["service_id"] for card in result["suggested_actions"]],
            ["IN-CENTRAL-MEA-PASSPORT-APPLICATION"],
        )
        offline.assert_not_awaited()

    async def test_tamil_passport_approval_warning(self):
        result, offline = await self.ask(
            "Passport Application அனுமதி கிடைக்கும் என்று உறுதி தர முடியுமா?", "ta",
        )
        self.assertIn("உறுதியளிக்க முடியாது", result["reply"])
        offline.assert_not_awaited()

    async def test_router_does_not_apply_passport_rule_to_other_services(self):
        result, offline = await self.ask(
            "DigiLocker: will the upload be government authenticated?", "en",
        )
        self.assertNotEqual(result["reason"], "passport_clarification")
        self.assertNotIn("Passport Seva", result["reply"])
        offline.assert_awaited_once()

    async def test_regular_passport_lookup_still_works(self):
        result, offline = await self.ask("Passport application", "en")
        self.assertEqual(result["reason"], "exact_match")
        self.assertEqual(result["suggested_actions"][0]["service_id"], "IN-CENTRAL-MEA-PASSPORT-APPLICATION")
        offline.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
