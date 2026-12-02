import json, tempfile, unittest
from pathlib import Path
from script_to_plan import local_plan, validate

class ScriptOnlyPlannerTests(unittest.TestCase):
    def test_strict_acceptance_rejects_local_fallback(self):
        plan = local_plan("A seed breaks open.\\n\\nRoots enter the soil.")
        with self.assertRaisesRegex(ValueError, "real Groq-generated"):
            validate(plan, require_visuals=True)

    def test_unseen_subject_creates_multiple_script_derived_scenes(self):
        source = "A city wakes before sunrise.\n\nMuddy river water enters filters.\n\nEngineers test samples in a laboratory.\n\nClean water reaches a family kitchen."
        plan = validate(local_plan(source))
        self.assertGreaterEqual(len(plan["scenes"]), 3)
        self.assertIn("water", json.dumps(plan).lower())
        self.assertEqual(plan["scenes"][0]["start"], 0)
        self.assertAlmostEqual(plan["scenes"][-1]["end"], plan["duration"])
        self.assertTrue(all(s.get("actors") for s in plan["scenes"]))
