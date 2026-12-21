import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "skills/yuzu-sd/scripts/pad_square.py"


class PaddingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "原图.png"
        self.out = self.source.with_name("留白版.png")

    def invoke(self, code):
        before = self.source.read_bytes()
        p = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.source),
                            str(self.out)], capture_output=True, timeout=20)
        self.assertEqual(p.returncode, code, (p.stdout, p.stderr))
        self.assertEqual(before, self.source.read_bytes())
        return json.loads(p.stdout)

    def test_pixel_identity(self):
        original = Image.new("RGBA", (1101, 930), (25, 19, 35, 0))
        original.paste("red", (20, 25, 1081, 850))
        original.putpixel((30, 30), (90, 39, 172, 123))
        original.save(self.source)
        report = self.invoke(0)
        self.assertEqual(report["warnings"], [])
        x, y = report["source_offset"]
        with Image.open(self.out) as output:
            restored = output.crop((x, y, x+original.width, y+original.height))
            self.assertEqual(restored.tobytes(), original.tobytes())

    def test_no_overwrite(self):
        im = Image.new("RGBA", (32, 32))
        im.putpixel((10, 10), (255, 0, 0, 255))
        im.save(self.source)
        self.out.write_bytes(b"existing")
        self.invoke(2)
        self.assertEqual(self.out.read_bytes(), b"existing")

    def test_edge_and_opaque_rejected(self):
        im = Image.new("RGBA", (64, 64))
        im.paste("green", (0, 4, 60, 54))
        im.save(self.source)
        self.invoke(2)
        Image.new("RGB", im.size, "white").save(self.source)
        self.invoke(2)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
