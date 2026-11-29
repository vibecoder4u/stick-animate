import unittest
from agent_runtime import parse_json_object

class JsonResponseParsingTests(unittest.TestCase):
    def test_parses_plain_json_object(self):
        self.assertEqual(parse_json_object('{"title":"Nova","scenes":[]}')["title"], "Nova")

    def test_extracts_json_object_from_markdown(self):
        source = 'Here is the plan: ' + chr(96)*3 + 'json\\n{"title":"Nova","scenes":[]}\\n' + chr(96)*3
        parsed = parse_json_object(source)
        self.assertEqual(parsed["title"], "Nova")

    def test_wraps_top_level_scene_array(self):
        parsed = parse_json_object('[{"start":0,"end":2,"description":"Opening"}]')
        self.assertEqual(parsed["scenes"][0]["description"], "Opening")

    def test_reads_text_content_blocks(self):
        parsed = parse_json_object([{ "type":"text", "text":'{"title":"Nova","scenes":[]}' }])
        self.assertEqual(parsed["title"], "Nova")

if __name__ == "__main__":
    unittest.main()