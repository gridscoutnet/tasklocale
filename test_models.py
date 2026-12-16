"""Opt-in tests. Point TASKLOCALE_TEST_PACKS at a directory with all five installed packs."""
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


@unittest.skipUnless(os.getenv("TASKLOCALE_TEST_PACKS"), "requires installed models")
class ModelTests(unittest.TestCase):
    def test_live_models(self):
        module = runpy.run_path("tasklocale")
        root = Path(os.environ["TASKLOCALE_TEST_PACKS"]).resolve()
        module["main"].__globals__["CONFIG"] = root
        lines = [
            "Created task 1.", "Completed 23 tasks.", "No tasks specified.", "No matches.",
            "Elapsed time: 3.25 seconds.", "Changed 'old 12' to 'new 23'.",
            "Completed task 999 'private 33'.", "Deleted 1 task.",
            "The project 'Maison' is 33% complete (2 of 3 tasks remaining).",
            "Value -33.00 is below +4.50.", "Moved 77 tasks from 77 projects.",
            "Task 007 is due on 2026-12-16.", "Created task 123456.",
            "Task 79ea7921-9aab-45fe-ae61-a788ecb81587 has changed.",
        ]
        for language in ("eo", "es", "fr", "it", "ru"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as cache:
                translator = module["Translator"](language)
                translator.cache = Path(cache)
                result = translator.translate(lines)
                self.assertFalse(translator.failed)
                self.assertNotEqual(result[0], lines[0])
                self.assertNotEqual(result[2], lines[2])
                self.assertIn("'private 33'", result[6])
                self.assertIn("79ea7921-9aab-45fe-ae61-a788ecb81587", result[-1])
                for src, dst in zip(lines, result):
                    self.assertEqual(module["tokens"](src), module["tokens"](dst), (src, dst))
                decimals = ["Elapsed time: 0.50 seconds.", "Elapsed time: 60.77 seconds."]
                translated = translator.translate(decimals)
                for src, dst in zip(decimals, translated):
                    self.assertNotEqual(src, dst)
                    self.assertEqual(module["tokens"](src), module["tokens"](dst))
                with patch.dict(module["main"].__globals__, request_translation=Mock(side_effect=OSError)):
                    self.assertEqual(translator.translate(lines), result)
                print(language, sum(a != b for a, b in zip(lines, result)), "changed of", len(lines))
