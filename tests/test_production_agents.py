import unittest
from unittest.mock import patch
from production_agents import _plan_story_in_chunks, _validate_plan, design_production
from agent_runtime import FreeLLM

class ProductionAgentTests(unittest.TestCase):
    def test_free_mode_generates_script_specific_multiple_scenes(self):
        story = ("A girl discovers a fossil in a desert cave. "
                 "She climbs a narrow staircase into a museum. "
                 "A giant dinosaur skeleton moves behind her.")
        plan = design_production(story, 30, "The Fossil")
        self.assertGreaterEqual(len(plan["scenes"]), 3)
        self.assertEqual(plan["design_metadata"]["creative_mode"], "deterministic")
        self.assertEqual(plan["design_metadata"]["pipeline"], "local-fallback-no-api")
        self.assertTrue(all(scene.get("description") for scene in plan["scenes"]))

    def test_structured_canvas_size_is_normalized(self):
        plan = {"size": {"width": 1280, "height": 720},
                "scenes": [{"start": 0, "end": 2}]}
        _validate_plan(plan)
        self.assertEqual(plan["size"], [1280, 720])

    def test_invalid_canvas_size_is_rejected(self):
        plan = {"size": {"width": "width", "height": "height"},
                "scenes": [{"start": 0, "end": 2}]}
        with self.assertRaisesRegex(ValueError, "numeric"):
            _validate_plan(plan)

    def test_short_ai_outline_recovers_to_full_local_storyboard(self):
        story = ("Alex lived near a big forest, but he had no friends. Every day, he walked alone. "
                 "One day, he tripped and his apples rolled everywhere. \"Oh no, I have to do everything "
                 "alone again,\" he said. Then a small hand picked up an apple. \"You dropped this! "
                 "Are you okay?\" asked Milo the Monkey. Milo helped him, and Alex laughed. "
                 "They found Tia the Turtle stuck on her back. Friends don't leave friends behind, "
                 "so they pushed together until Tia was free. Then a storm came. A big tree blocked "
                 "the road. \"Need a paw?\" said Bruno the Bear. Together, they moved the tree. "
                 "That evening, Alex walked home with friends. A true friend stays when the storm comes.")
        class ShortOutline:
            available = True
            model = "test-model"
            def json_completion(self, system, user, temperature, completion_tokens=None):
                return {"title": "Alex and the Forest of Friends", "size": [1280, 720], "fps": 24,
                        "scenes": [
                            {"start": 0, "end": 3, "description": "Alex alone"},
                            {"start": 3, "end": 6, "description": "Milo arrives"},
                            {"start": 6, "end": 9, "description": "Friends go home"},
                        ]}
        plan = design_production(story, title="Alex and the Forest of Friends", llm=ShortOutline())
        self.assertGreaterEqual(len(plan["scenes"]), 9)
        self.assertEqual(plan["design_metadata"]["creative_mode"], "hybrid_storyboard_recovery")
        self.assertIn("monkey", " ".join(str(s.get("actor", {})) for s in plan["scenes"]))
        self.assertIn("turtle", " ".join(str(s.get("actor", {})) for s in plan["scenes"]))
        self.assertIn("bear", " ".join(str(s.get("actor", {})) for s in plan["scenes"]))
        self.assertTrue(any(s.get("props") for s in plan["scenes"]))

    def test_ai_plan_must_cover_each_script_paragraph(self):
        story = "Alex meets Milo.\n\nThey rescue Tia.\n\nBruno helps move the tree."
        short_plan = {"scenes": [{"start": 0, "end": 2}, {"start": 2, "end": 4}]}
        with self.assertRaisesRegex(ValueError, "Story coverage incomplete"):
            _validate_plan(short_plan, story=story)
        complete_plan = {"scenes": [
            {"start": 0, "end": 2, "description": "Alex meets Milo"},
            {"start": 2, "end": 4, "description": "They rescue Tia"},
            {"start": 4, "end": 6, "description": "Bruno helps move the tree"},
        ]}
        self.assertEqual(_validate_plan(complete_plan, story=story), 6.0)

    def test_one_paragraph_story_requires_real_storyboard_coverage(self):
        story = ("Alex tripped and apples rolled away. Milo the Monkey helped him. "
                 "They found Tia the Turtle stuck on her back. A storm arrived and a tree blocked the road. "
                 "Bruno the Bear helped them push the tree aside. They walked home together as friends.")
        short = {"scenes": [{"start": 0, "end": 3}, {"start": 3, "end": 7}]}
        with self.assertRaisesRegex(ValueError, "require at least"):
            _validate_plan(short, story=story)

    def test_story_coverage_is_generic_not_tied_to_demo_characters(self):
        story = ("At dusk, a young astronaut discovers a glowing crystal compass inside an abandoned observatory. "
                 "The compass projects a map across the ceiling, revealing a hidden path through an ice canyon. "
                 "A small repair robot follows the astronaut as they cross the frozen bridge and reach the signal tower before sunrise.")
        descriptions = [
            "An astronaut approaches an abandoned observatory at dusk",
            "The astronaut discovers a glowing crystal compass",
            "The compass projects a map across the ceiling",
            "A hidden path appears on the observatory ceiling",
            "The astronaut and repair robot enter an ice canyon",
            "They carefully cross a frozen bridge",
            "The signal tower appears beyond the canyon",
            "The astronaut reaches the tower before sunrise",
        ]
        plan = {"scenes": [
            {"start": i * 3, "end": (i + 1) * 3, "description": description}
            for i, description in enumerate(descriptions)
        ]}
        self.assertEqual(_validate_plan(plan, story=story), 24.0)
        for scene in plan["scenes"]:
            scene["description"] = "A person moves through the scene"
            scene["caption"] = "A person moves through the scene"
        with self.assertRaisesRegex(ValueError, "too generic"):
            _validate_plan(plan, story=story)

    def test_auto_mode_preserves_natural_ai_timeline_without_stretching(self):
        plan = {"scenes": [{"start": 0, "end": 3.2}, {"start": 3.2, "end": 11.8}, {"start": 11.8, "end": 16.4}]}
        self.assertEqual(_validate_plan(plan, 30, 24, "auto"), 16.4)
        self.assertEqual(plan["scenes"][1]["start"], 3.2)
        self.assertEqual(plan["scenes"][-1]["end"], 16.4)

    def test_auto_mode_rejects_real_gaps_and_overlaps(self):
        with self.assertRaisesRegex(ValueError, "gap"):
            _validate_plan({"scenes": [{"start": 0, "end": 4}, {"start": 5, "end": 8}]}, None, 24, "auto")
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            _validate_plan({"scenes": [{"start": 0, "end": 5}, {"start": 4, "end": 8}]}, None, 24, "auto")

    def test_strict_mode_enforces_requested_runtime(self):
        plan = {"scenes": [{"start": 0, "end": 29.9}]}
        self.assertEqual(_validate_plan(plan, 30, 24, "strict"), 30.0)
        with self.assertRaisesRegex(ValueError, "Strict duration"):
            _validate_plan({"scenes": [{"start": 0, "end": 12}]}, 30, 24, "strict")

    def test_fallback_auto_timing_is_not_forced_to_target(self):
        story = "A boy waits alone. " + "He speaks with a friend and laughs. " * 4
        plan = design_production(story, 30, "Pacing test")
        self.assertNotEqual(plan["duration"], 30)
        self.assertEqual(plan["design_metadata"]["duration_policy"], "auto")

    def test_fallback_does_not_reuse_railway_story(self):
        plan = design_production("A fisherman rows across a lake. A storm breaks over the water. "
                                 "A strange light rises beneath his boat.", 24, "The Lake")
        descriptions = " ".join(s["description"].lower() for s in plan["scenes"])
        self.assertIn("fisherman", descriptions)
        self.assertNotIn("railway station", descriptions)

    def test_free_llm_is_optional(self):
        with patch.dict("os.environ", {"GROQ_API_KEY": ""}):
            self.assertFalse(FreeLLM().available)


    def test_visual_concept_director_runs_as_separate_second_ai_stage(self):
        class TwoStageLLM:
            available = True
            model = "test-model"
            def __init__(self):
                self.calls = 0
            def json_completion(self, system, user, temperature, completion_tokens=None):
                self.calls += 1
                if self.calls == 1:
                    return {"title": "The Attention Trap", "size": [1280, 720], "fps": 24,
                            "scenes": [
                                {"start": 0, "end": 3, "description": "A student tries to focus"},
                                {"start": 3, "end": 6, "description": "Distractions pull the student away"},
                                {"start": 6, "end": 9, "description": "The student regains focus"},
                            ]}
                return {"scene_overlays": [{
                    "scene_index": 1,
                    "visual_overlays": [{
                        "asset": "custom_concept",
                        "visual_type": "sticker",
                        "visual_design": {
                            "name": "attention web",
                            "description": "A web of glowing distractions pulling a small central focus point",
                            "elements": [
                                {"type": "circle", "x": 64, "y": 64, "r": 12, "fill": "#F5D76E"},
                                {"type": "line", "x1": 64, "y1": 64, "x2": 18, "y2": 18, "stroke": "#7DB7D8"},
                                {"type": "line", "x1": 64, "y1": 64, "x2": 110, "y2": 18, "stroke": "#7DB7D8"},
                                {"type": "line", "x1": 64, "y1": 64, "x2": 18, "y2": 110, "stroke": "#7DB7D8"},
                                {"type": "line", "x1": 64, "y1": 64, "x2": 110, "y2": 110, "stroke": "#7DB7D8"},
                            ],
                        },
                    }],
                }]}
        llm = TwoStageLLM()
        plan = design_production(
            "Attention is pulled in many directions. A student struggles to focus. The student regains control.",
            title="The Attention Trap", llm=llm,
        )
        self.assertEqual(llm.calls, 2)
        self.assertEqual(plan["design_metadata"]["api_requests"], 2)
        self.assertEqual(plan["design_metadata"]["custom_visual_concepts"], 1)
        self.assertEqual(len(plan["scenes"][1]["visual_overlays"]), 1)



    def test_story_chunker_splits_long_script_on_sentence_boundaries(self):
        from production_agents import _split_story_chunks
        story = " ".join(
            f"Person {i} takes a distinct action and learns an important lesson."
            for i in range(30)
        )
        chunks = _split_story_chunks(story, max_words=35)
        self.assertGreater(len(chunks), 3)
        self.assertEqual(" ".join(chunks), story)
        self.assertTrue(all(len(chunk.split()) <= 42 for chunk in chunks))

    def test_chunked_storyboard_repairs_model_timing_and_extracts_cast(self):
        import json

        class ChunkLLM:
            def __init__(self):
                self.calls = 0
                self.cast = []
            def json_completion(self, system, user, temperature, completion_tokens=None):
                self.calls += 1
                self.cast = json.loads(user)["full_cast_names"]
                return {"scenes": [
                    {"start": 0, "end": 2, "description": "Aarav compares his career"},
                    {"start": 3, "end": 5, "description": "Meera scrolls social media"},
                    {"start": 4, "end": 7, "description": "Rohan talks with his parents"},
                ], "assets": []}

        llm = ChunkLLM()
        plan = _plan_story_in_chunks(
            llm,
            "Aarav is 29 and compares his career. Meera is 28 and scrolls social media. Rohan is 30 and feels family pressure.",
            "The Comparison Trap",
            24,
        )
        self.assertEqual(llm.calls, 1)
        self.assertEqual(llm.cast, ["Aarav", "Meera", "Rohan"])
        self.assertEqual(
            [(scene["start"], scene["end"]) for scene in plan["scenes"]],
            [(0.0, 2.0), (2.0, 4.0), (4.0, 7.0)],
        )
        self.assertEqual(plan["duration"], 7.0)

if __name__ == "__main__":
    unittest.main()
