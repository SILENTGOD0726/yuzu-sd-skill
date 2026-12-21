import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "skills/yuzu-sd/scripts/check_png.py"


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "示例 image.png"

    def verify(self, code, *args):
        before = self.path.read_bytes() if self.path.exists() else None
        process = subprocess.run([sys.executable, str(SCRIPT), str(self.path), *args],
                                 capture_output=True, text=True, timeout=20)
        self.assertEqual(process.returncode, code, process.stdout + process.stderr)
        self.assertEqual(before, self.path.read_bytes() if self.path.exists() else None)
        return json.loads(process.stdout) if process.stdout else {}

    def test_good(self):
        im = Image.new("RGBA", (1200, 1200))
        im.paste("red", (120, 140, 1080, 1060))
        im.putpixel((0, 0), (0, 0, 0, 2))
        im.save(self.path)
        r = self.verify(0)
        self.assertEqual(r["warnings"], [])
        self.assertEqual(r["margins_ltrb"], [120, 140, 120, 140])
        self.assertEqual(r["span_fraction"], 0.8)

    def test_palette(self):
        im = Image.new("P", (1200, 1200), 0)
        im.putpalette([255, 255, 255, 0, 0, 0])
        im.paste(1, (120, 120, 1080, 1080))
        im.save(self.path, transparency=0)
        self.assertEqual(self.verify(0)["opaque_pixels"], 960 ** 2)

    def test_flattened_rgba(self):
        Image.new("RGBA", (1024, 1024), "white").save(self.path)
        self.assertIn("no_fully_transparent_pixels", self.verify(1)["errors"])
        self.verify(0, "--background", "opaque")

    def test_empty(self):
        Image.new("RGBA", (1024, 1024)).save(self.path)
        self.assertIn("no_visible_subject", self.verify(1)["errors"])
        self.verify(1, "--background", "opaque")

    def test_scene(self):
        Image.new("RGB", (1280, 720)).save(self.path)
        errors = self.verify(1)["errors"]
        self.assertIn("below_min_side", errors)
        self.assertIn("wrong_aspect_ratio", errors)
        self.verify(0, "--background", "opaque", "--ratio", "16:9", "--min-side", "720")
        self.verify(0, "--background", "opaque", "--ratio", "any", "--min-side", "720")

    def test_edge_warning(self):
        im = Image.new("RGBA", (1024, 1024))
        im.paste("blue", (0, 12, 950, 995))
        im.save(self.path)
        self.assertIn("touches_edge", self.verify(0)["warnings"])
        self.assertEqual(self.verify(0, "--no-framing")["warnings"], [])

    def test_unreadable(self):
        self.verify(2)
        self.path.write_bytes(b"truncated")
        self.verify(2)

    def test_invalid_options(self):
        self.verify(2, "--ratio", "1:0")
        self.verify(2, "--min-side", "0")

    def test_wrong_container(self):
        Image.new("RGB", (32, 32)).save(self.path, "JPEG")
        self.assertIn("not_png", self.verify(1)["errors"])

    def test_animated(self):
        im = Image.new("RGBA", (30, 30))
        im.save(self.path, save_all=True, append_images=[Image.new("RGBA", im.size, "red")])
        self.assertIn("multiple_frames", self.verify(1)["errors"])


if __name__ == "__main__":
    unittest.main()
