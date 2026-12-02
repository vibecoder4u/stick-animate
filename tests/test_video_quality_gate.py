import unittest
from pathlib import Path
from video_quality_gate import inspect_video


class VideoQualityGateUnitTests(unittest.TestCase):
    def test_module_exposes_inspection_contract(self):
        self.assertTrue(callable(inspect_video))

    def test_missing_video_is_rejected_before_ffprobe(self):
        with self.assertRaisesRegex(ValueError, "missing or suspiciously small"):
            inspect_video(Path("this-file-does-not-exist.mp4"))


if __name__ == "__main__":
    unittest.main()
