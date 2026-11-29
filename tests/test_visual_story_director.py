import unittest

from visual_story_director import apply_visual_direction, classify_beat, split_script_beats


class VisualStoryDirectorTests(unittest.TestCase):
    def test_script_is_split_into_ordered_beats(self):
        beats = split_script_beats("Maya felt afraid. She ran outside.\n\nThen she found her friend.")
        self.assertEqual(len(beats), 3)
        self.assertIn("Maya", beats[0])
        self.assertIn("friend", beats[2])

    def test_different_script_beats_get_different_story_roles(self):
        opening = classify_beat("A lonely boy entered the empty room.", 0, 4)
        action = classify_beat("He ran toward the door.", 1, 4)
        discovery = classify_beat("Suddenly, he discovered a letter.", 2, 4)
        ending = classify_beat("He understood that his friend had returned.", 3, 4)
        self.assertEqual(opening["role"], "opening")
        self.assertEqual(action["action"], "run")
        self.assertEqual(discovery["role"], "discovery")
        self.assertEqual(ending["role"], "discovery")

    def test_direction_adds_script_specific_intent_and_camera_defaults(self):
        plan = {
            "scenes": [
                {"start": 0, "end": 3, "description": "A woman enters a quiet classroom.",
                 "actors": [{"character_id": "woman_1", "expression": "neutral", "keyframes": []}]},
                {"start": 3, "end": 6, "description": "She suddenly discovers the answer in a book.",
                 "camera": {"zoom_start": 1.0, "zoom_end": 1.02}},
                {"start": 6, "end": 9, "description": "She smiles and celebrates with her friend."},
            ]
        }
        script = ("A woman enters a quiet classroom. "
                  "She suddenly discovers the answer in a book. "
                  "She smiles and celebrates with her friend.")
        result = apply_visual_direction(plan, script)
        self.assertEqual(result["design_metadata"]["visual_direction"]["scene_count"], 3)
        self.assertEqual(result["scenes"][0]["visual_direction"]["purpose"], "opening")
        self.assertEqual(result["scenes"][1]["visual_direction"]["purpose"], "discovery")
        self.assertEqual(result["scenes"][1]["camera"]["zoom_end"], 1.02)
        self.assertIn("shot_type", result["scenes"][1]["camera"])
        self.assertEqual(result["scenes"][0]["actors"][0]["expression"], "neutral")
        self.assertIn("script_evidence", result["scenes"][2]["visual_direction"])

    def test_authored_camera_choices_are_preserved(self):
        plan = {"scenes": [{"start": 0, "end": 2, "description": "A man runs.",
                            "camera": {"shot_type": "custom_tracking", "zoom_start": 1.2}}]}
        apply_visual_direction(plan, "A man runs.")
        self.assertEqual(plan["scenes"][0]["camera"]["shot_type"], "custom_tracking")
        self.assertEqual(plan["scenes"][0]["camera"]["zoom_start"], 1.2)

    def test_scene_matching_prefers_specific_beat_over_repeated_common_words(self):
        script = "Maya entered the classroom and sat down. Maya found a hidden letter beneath the desk. Maya ran outside to meet her brother."
        plan = {"scenes": [
            {"start": 0, "end": 2, "description": "Maya entered the classroom and sat down."},
            {"start": 2, "end": 4, "description": "Maya found a hidden letter beneath the desk."},
            {"start": 4, "end": 6, "description": "Maya ran outside to meet her brother."},
        ]}
        apply_visual_direction(plan, script)
        indices = [scene["visual_direction"]["script_beat_index"] for scene in plan["scenes"]]
        self.assertEqual(indices, [0, 1, 2])
        self.assertEqual(plan["scenes"][1]["visual_direction"]["dominant_focus"], "letter")
        self.assertEqual(plan["scenes"][2]["visual_direction"]["visible_action"], "run")

    def test_inferred_emotion_uses_an_expression_supported_by_renderer(self):
        plan = {"scenes": [{"start": 0, "end": 2, "description": "A terrified woman froze in fear.",
                           "actors": [{"character_id": "woman_1", "expression": "neutral"}]}]}
        apply_visual_direction(plan, "A terrified woman froze in fear.")
        self.assertEqual(plan["scenes"][0]["actors"][0]["expression"], "fear")

    def test_inferred_action_changes_idle_actor_keyframes(self):
        plan = {"scenes": [{"start": 0, "end": 3, "description": "Maya ran toward the door.",
                           "actors": [{"character_id": "woman_1", "species": "human",
                                       "keyframes": [{"t": 0, "x": 300, "y": 610, "pose": "idle"},
                                                     {"t": 1, "x": 500, "y": 610, "pose": "idle"}]}]}]}
        apply_visual_direction(plan, "Maya ran toward the door.")
        poses = [key["pose"] for key in plan["scenes"][0]["actors"][0]["keyframes"]]
        self.assertEqual(poses, ["run", "run"])
        self.assertEqual(plan["scenes"][0]["visual_direction"]["actors_given_inferred_action"], 1)

    def test_city_story_gets_specific_sets_and_protagonist_continuity(self):
        scenes = [
            {"start": 0, "end": 3, "environment": "street",
             "description": "Nova City glows with neon windows.",
             "actor": {"species": "human", "character_id": "man_1", "age_variant": "adult",
                       "keyframes": [{"t": 0, "x": 300, "y": 610, "pose": "idle"},
                                     {"t": 1, "x": 340, "y": 610, "pose": "idle"}]}},
            {"start": 3, "end": 6, "environment": "street",
             "description": "Mira tends her rooftop garden.",
             "actor": {"species": "human", "character_id": "man_1", "age_variant": "adult",
                       "keyframes": [{"t": 0, "x": 300, "y": 610, "pose": "idle"},
                                     {"t": 1, "x": 340, "y": 610, "pose": "idle"}]}},
            {"start": 6, "end": 9, "environment": "corridor",
             "description": "Inside, the gears were jammed tight.",
             "actor": {"species": "human", "character_id": "man_3", "age_variant": "elderly",
                       "keyframes": [{"t": 0, "x": 300, "y": 610, "pose": "idle"},
                                     {"t": 1, "x": 340, "y": 610, "pose": "idle"}]}},
            {"start": 9, "end": 12, "environment": "corridor",
             "description": "The clock gave a deep metallic chime.",
             "actor": {"species": "human", "character_id": "man_1", "age_variant": "adult",
                       "keyframes": [{"t": 0, "x": 300, "y": 610, "pose": "idle"},
                                     {"t": 1, "x": 340, "y": 610, "pose": "idle"}]}},
        ]
        story = ("Mira is a young woman inventor. She tends her rooftop garden. "
                 "Inside, she finds the gears jammed. The clock gives a metallic chime.")
        apply_visual_direction({"scenes": scenes}, story)
        self.assertEqual([scene["environment"] for scene in scenes],
                         ["city", "rooftop", "clocktower", "clocktower"])
        self.assertTrue(all(scene["actor"]["character_id"] == "woman_1" for scene in scenes))
        self.assertTrue(all(scene["actor"]["age_variant"] == "adult" for scene in scenes))
        self.assertEqual(scenes[3]["visual_events"][0]["type"], "metal_clang")

    def test_ai_scene_order_and_narration_follow_script_beats(self):
        script = ("Mira picked up the brass gear. The clock gave a metallic chime. "
                  "She returned to her rooftop. Her garden glowed in the morning light.")
        scenes = [
            {"start": 0, "end": 2, "description": "Mira returns to her rooftop."},
            {"start": 2, "end": 4, "description": "The clock emits a metallic chime."},
            {"start": 4, "end": 6, "description": "Mira picks up the brass gear."},
            {"start": 6, "end": 8, "description": "Her garden glows in the morning light."},
        ]
        plan = {"duration": 8, "scenes": scenes}
        apply_visual_direction(plan, script)
        descriptions = [scene["description"] for scene in plan["scenes"]]
        self.assertIn("picks up", descriptions[0])
        self.assertIn("chime", descriptions[1])
        self.assertIn("rooftop", descriptions[2])
        spoken = " ".join(scene["narration"] for scene in plan["scenes"])
        for sentence in ("picked up the brass gear", "metallic chime", "returned to her rooftop", "garden glowed"):
            self.assertIn(sentence, spoken.lower())

    def test_normalized_ai_actor_coordinates_become_pixels(self):
        script = "Mira is an inventor. She looks up at the clock. She reaches for a gear."
        plan = {"scenes": [{
            "start": 0, "end": 3, "description": "Mira reaches for a gear.",
            "actors": [{"character_id": "man_1", "species": "human",
                        "keyframes": [{"t": 0, "x": 0.5, "y": 0.75, "pose": "idle"},
                                      {"t": 1, "x": 0.6, "y": 0.8, "pose": "idle"}]}]
        }]}
        apply_visual_direction(plan, script)
        keys = plan["scenes"][0]["actors"][0]["keyframes"]
        self.assertEqual(keys[0]["x"], 640)
        self.assertEqual(keys[0]["y"], 540)
        self.assertEqual(plan["scenes"][0]["actors"][0]["character_id"], "woman_1")

    def test_empty_or_non_dict_metadata_is_recovered(self):
        plan = {"design_metadata": "old metadata", "scenes": [{"start": 0, "end": 1, "description": "A quiet room."}]}
        apply_visual_direction(plan, "A quiet room.")
        self.assertIsInstance(plan["design_metadata"], dict)
        self.assertEqual(plan["design_metadata"]["visual_direction"]["version"], 2)


if __name__ == "__main__":
    unittest.main()
