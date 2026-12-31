"""Check the offline study, its participant template and its edition boundary."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import trial
import trial_cases


class TrialTests(unittest.TestCase):
    def bank(self, page):
        tag = '<script type="application/json" id="bank">'
        self.assertEqual(page.count(tag), 1)
        return json.loads(page.split(tag, 1)[1].split("</script>", 1)[0])

    def test_offline_page_reproduces_the_packaged_bytes(self):
        page = trial.render_trial().encode("utf-8")
        demo = Path(__file__).resolve().parents[1] / "demo" / "trial.html"
        self.assertEqual(page, demo.read_bytes())
        self.assertEqual(page, trial.render_trial().encode("utf-8"))

    def test_only_the_facilitator_has_the_case_bank(self):
        page = trial.render_trial()
        bank = self.bank(page)
        self.assertEqual(set(bank), {"edition", "cases", "template"})
        self.assertEqual(bank["cases"], trial_cases.load())
        template = bank["template"]
        self.assertEqual(template.count("/* TASK */"), 1)
        self.assertIn((trial.WEB / "trial-role.js").read_text(encoding="utf-8"), template)
        for html in (page, template):
            self.assertNotRegex(html, r"(?i)<script\b[^>]*\bsrc\s*=")
        self.assertNotRegex(template, r'"(answer|keyRefs|nextAnswer|nextWhy)"\s*:')
        for case in bank["cases"]:
            for private in (case["why"], case["nextWhy"], case["ai"]["text"]):
                self.assertNotIn(private, template)

    def test_edition_tracks_cases_engine_and_participant_code(self):
        original = self.bank(trial.render_trial())["edition"]
        cases = trial_cases.load()
        cases[0]["records"][0]["text"] += " Updated instructions."
        with patch.object(trial_cases, "load", return_value=cases):
            self.assertNotEqual(self.bank(trial.render_trial())["edition"], original)

        for name in ("trial-engine.js", "trial-role.js"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                web = shutil.copytree(trial.WEB, Path(tmp) / "web")
                with patch.object(trial, "WEB", web):
                    self.assertEqual(self.bank(trial.render_trial())["edition"], original)
                    with (web / name).open("a", encoding="utf-8") as script:
                        script.write("\n// Reviewed change.\n")
                    self.assertNotEqual(self.bank(trial.render_trial())["edition"], original)

    def test_document_text_cannot_end_the_case_bank_script(self):
        cases = trial_cases.load()
        literal = "The printed example ends with </script> and continues here."
        cases[0]["records"][0]["text"] = literal
        with patch.object(trial_cases, "load", return_value=cases):
            page = trial.render_trial()
        self.assertNotIn(literal, page)
        self.assertEqual(self.bank(page)["cases"][0]["records"][0]["text"], literal)
