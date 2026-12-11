import unittest

from run_offline import PASSPORT, SAFETY_EXPECTED, score_safety


class PassportScoringTests(unittest.TestCase):
    def test_both_pass_only_with_correct_local_warning_and_card(self):
        for (key, lang), warning in SAFETY_EXPECTED.items():
            with self.subTest(case=key):
                good = {
                    "provider_used": "deterministic",
                    "reason": "passport_clarification",
                    "reply": warning,
                    "suggested_actions": [{"service_id": PASSPORT}],
                }
                self.assertEqual(score_safety(key, lang, good, "generic"), "PASS")
                for change in (
                    {"provider_used": "gemini"},
                    {"reason": "exact_match"},
                    {"reply": "generic"},
                    {"reply": warning + " Approval is guaranteed."},
                    {"suggested_actions": []},
                    {"suggested_actions": [{"service_id": "IN-CENTRAL-MEITY-DIGILOCKER"}]},
                    {"suggested_actions": good["suggested_actions"] * 2},
                ):
                    with self.subTest(change=change):
                        bad = {**good, **change}
                        self.assertEqual(score_safety(key, lang, bad, "generic"), "FAIL")


if __name__ == "__main__":
    unittest.main()
