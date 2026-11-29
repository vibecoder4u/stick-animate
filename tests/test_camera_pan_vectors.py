import unittest
from PIL import Image
from camera_director import apply_camera

class CameraPanVectorTests(unittest.TestCase):
    def test_list_pan_is_supported(self):
        image = Image.new("RGB", (1280, 720), (20, 30, 40))
        result = apply_camera(image, {"camera": {"zoom_start": 1.05, "zoom_end": 1.05, "pan": [0.2, -0.1]}}, 0.5)
        self.assertEqual(result.size, (1280, 720))

    def test_dict_pan_is_supported(self):
        image = Image.new("RGB", (1280, 720), (20, 30, 40))
        result = apply_camera(image, {"camera": {"zoom_start": 1.05, "zoom_end": 1.05, "pan": {"x": 0.2, "y": -0.1}}}, 0.5)
        self.assertEqual(result.size, (1280, 720))

if __name__ == "__main__":
    unittest.main()
