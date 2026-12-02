import unittest

from agent_runtime import _parse_json_object


class GroqJsonParsingTests(unittest.TestCase):
    def test_parses_plain_json_object(self):
        self.assertEqual(_parse_json_object('{"scenes": [], "duration": 12}'),
                         {"scenes": [], "duration": 12})

    def test_parses_fenced_json_object(self):
        self.assertEqual(_parse_json_object('```json\n{"title": "A story"}\n```'),
                         {"title": "A story"})

    def test_extracts_object_from_short_preamble(self):
        self.assertEqual(_parse_json_object('Result:\n{"title": "A story", "meta": {"ok": true}}\nDone.'),
                         {"title": "A story", "meta": {"ok": True}})

    def test_handles_braces_and_escaped_quotes_inside_strings(self):
        value = _parse_json_object(r'prefix {"description": "A \"train\" {on tracks}"} suffix')
        self.assertEqual(value["description"], 'A "train" {on tracks}')

    def test_rejects_non_object_json(self):
        with self.assertRaisesRegex(ValueError, "JSON object"):
            _parse_json_object('[1, 2, 3]')

    def test_rejects_incomplete_json(self):
        with self.assertRaisesRegex(ValueError, "incomplete JSON object"):
            _parse_json_object('{"scenes": [')


if __name__ == "__main__":
    unittest.main()
