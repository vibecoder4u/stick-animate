import unittest
from unittest.mock import patch
from production_agents import _validate_plan, design_production, _story_chunks, _chunked_story_plan, _expand_compact_scene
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


    def test_story_chunks_preserve_authored_paragraph_boundaries(self):
        story = "Maya enters the classroom. She opens her notes.\n\nThe projector fails. Everyone turns to look.\n\nMaya takes a breath."
        chunks = _story_chunks(story, max_words=110)
        self.assertEqual(len(chunks), 3)
        self.assertIn("Maya enters the classroom.", chunks[0])
        self.assertIn("The projector fails.", chunks[1])
        self.assertEqual(chunks[2], "Maya takes a breath.")

    def test_story_chunks_split_long_scripts_at_sentence_boundaries(self):
        story = " ".join(f"Sentence {i} has enough words to describe a meaningful story beat and its visible action." for i in range(1, 16))
        chunks = _story_chunks(story, max_words=45)
        self.assertGreater(len(chunks), 2)
        self.assertEqual(" ".join(chunks), story)
        self.assertTrue(all(chunk.endswith(".") for chunk in chunks))

    def test_chunked_ai_plan_assembles_continuous_timeline(self):
        class ChunkLLM:
            available = True
            model = "test-model"
            def __init__(self):
                self.calls = []
            def json_completion(self, system, user, temperature):
                self.calls.append(user)
                return {"scenes": [
                    {"start": 0, "end": 3, "description": f"Section {len(self.calls)} begins", "environment": "city"},
                    {"start": 3, "end": 6, "description": f"Section {len(self.calls)} continues", "environment": "city"},
                ]}
        story = " ".join(f"Beat {i} shows the protagonist taking a distinct action." for i in range(1, 25))
        llm = ChunkLLM()
        capabilities = {"schema_version": 1, "characters": {"native_species": ["human"]},
                        "environments": {"animated_backgrounds": ["beach"]}}
        plan = _chunked_story_plan(llm, story, "Chunk Test", 24, None, "auto", capabilities)
        self.assertEqual(len(llm.calls), plan["design_metadata"]["planning_chunks"])
        self.assertGreater(len(llm.calls), 1)
        self.assertEqual(plan["scenes"][0]["start"], 0)
        for previous, current in zip(plan["scenes"], plan["scenes"][1:]):
            self.assertEqual(previous["end"], current["start"])
        self.assertEqual(plan["duration"], 6 * len(llm.calls))

    def test_compact_groq_scene_supports_seven_actors(self):
        class SevenActorLLM:
            available = True
            model = "test-model"
            def json_completion(self, system, user, temperature):
                self.system = system
                return {
                    "environment": "school classroom",
                    "description": "Seven classmates react as the teacher enters.",
                    "camera": "wide",
                    "actors": [
                        {"name": f"Student {i}", "species": "human", "appearance": "distinct school uniform",
                         "emotion": "surprised", "action": "turns toward the door",
                         "poses": ["sitting", "looking toward the door"]}
                        for i in range(1, 8)
                    ],
                    "props": [{"name": "desk", "action": "stays in the classroom"}],
                }
        llm = SevenActorLLM()
        capabilities = {"schema_version": 1, "characters": {"native_species": ["human"]},
                        "environments": {"animated_backgrounds": []}}
        plan = _chunked_story_plan(
            llm, "Seven classmates react as the teacher enters the classroom.",
            "Classroom Group", 24, None, "auto", capabilities
        )
        scene = plan["scenes"][0]
        self.assertEqual(len(scene["actors"]), 7)
        self.assertTrue(all(len(actor["keyframes"]) == 2 for actor in scene["actors"]))
        self.assertEqual(scene["environment"], "school classroom")
        self.assertEqual(scene["camera"]["shot_type"], "wide")
        self.assertEqual(len(scene["props"]), 1)
        self.assertIn("UP TO SEVEN actors", llm.system)

    def test_chunked_ai_plan_repairs_missing_scene_timestamps(self):
        class MissingTimingLLM:
            available = True
            model = "test-model"
            def json_completion(self, system, user, temperature):
                return {"scenes": [
                    {"description": "A child folds a paper boat", "duration_seconds": 4},
                    {"description": "The boat floats into the rain"},
                ]}
        capabilities = {"schema_version": 1, "characters": {"native_species": ["human"]},
                        "environments": {"animated_backgrounds": []}}
        plan = _chunked_story_plan(
            MissingTimingLLM(), "A child folds a paper boat. The boat floats into the rain.",
            "Timing Repair Test", 24, None, "auto", capabilities
        )
        self.assertEqual(plan["scenes"][0]["start"], 0)
        self.assertEqual(plan["scenes"][0]["end"], 4)
        self.assertEqual(plan["scenes"][1]["start"], 4)
        self.assertEqual(plan["scenes"][1]["end"], 10)
        self.assertIn("normalized", plan["design_metadata"]["timing_normalization"])

    def test_chunked_ai_plan_normalizes_json_string_scene_objects(self):
        class StringSceneLLM:
            available = True
            model = "test-model"
            def json_completion(self, system, user, temperature):
                return {"scenes": [
                    '{"start": 0, "end": 4, "description": "Maya enters the room"}',
                    '{"start": 4, "end": 8, "description": "Maya sits at her desk"}',
                ]}
        capabilities = {"schema_version": 1, "characters": {"native_species": ["human"]},
                        "environments": {"animated_backgrounds": []}}
        plan = _chunked_story_plan(
            StringSceneLLM(), "Maya enters the room. Maya sits at her desk.",
            "String Scene Test", 24, None, "auto", capabilities
        )
        self.assertEqual(len(plan["scenes"]), 2)
        self.assertEqual(plan["scenes"][0]["start"], 0)
        self.assertEqual(plan["scenes"][1]["start"], 4)
        self.assertEqual(plan["duration"], 8)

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

    def test_incomplete_ai_storyboard_fails_without_deterministic_substitution(self):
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
            def json_completion(self, system, user, temperature):
                return {"title": "Alex and the Forest of Friends", "size": [1280, 720], "fps": 24,
                        "scenes": [
                            {"start": 0, "end": 3, "description": "Alex alone"},
                            {"start": 3, "end": 6, "description": "Milo arrives"},
                            {"start": 6, "end": 9, "description": "Friends go home"},
                        ]}
        with self.assertRaisesRegex(Exception, "refusing to substitute deterministic scenes"):
            design_production(story, title="Alex and the Forest of Friends", llm=ShortOutline())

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

if __name__ == "__main__":
    unittest.main()
