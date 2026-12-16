"""Exercise the photo restoration CLI with synthetic images only."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "photo-ink-wash" / "scripts" / "blend.py"
PHOTO, ART, PATCH = (25, 95, 150), (235, 210, 175), (190, 45, 60)


class PhotoInkWashTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.assets = self.root / "scene"
        self.assets.mkdir()
        self.output = self.root / "result.png"
        self.source = Image.new("RGB", (160, 120), PHOTO)
        self.source.paste(PATCH, (60, 56, 68, 64))
        self.source.save(self.assets / "photo.png")
        Image.new("RGB", (320, 240), ART).save(self.assets / "art.png")
        self.region = {
            "points": [[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]],
            "feather": 0.04,
        }
        self.spec = {"photo": "photo.png", "art": "art.png", "regions": [self.region]}

    def run_blend(self, *args, output=None, success=True):
        spec = self.assets / "blend.json"
        spec.write_text(json.dumps(self.spec), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--spec", spec, "--output", output or self.output, *args],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)

    def test_photo_core_outward_feather_and_distant_ink(self):
        mask = self.root / "mask.png"
        self.run_blend("--mask", mask)
        with Image.open(self.output) as image, Image.open(mask) as alpha:
            self.assertEqual(image.size, self.source.size)
            self.assertEqual(alpha.size, image.size)
            core = (41, 31, 119, 89)
            self.assertEqual(image.crop(core).tobytes(), self.source.crop(core).tobytes())
            self.assertEqual(image.getpixel((5, 60)), ART)
            self.assertEqual(alpha.getpixel((5, 60)), 0)
            self.assertEqual(alpha.getpixel((41, 60)), 255)
            self.assertTrue(any(0 < alpha.getpixel((x, 60)) < 255 for x in range(6, 40)))

    def test_disjoint_regions_survive_resizing(self):
        self.spec["regions"].append({
            "points": [[0.85, 0.05], [0.95, 0.05], [0.95, 0.15], [0.85, 0.15]],
            "feather": 0.02,
        })
        self.run_blend("--long-edge", "320")
        with Image.open(self.output) as image:
            self.assertEqual(image.size, (320, 240))
            self.assertEqual(image.getpixel((160, 120)), PHOTO)
            self.assertEqual(image.getpixel((288, 24)), PHOTO)
            self.assertEqual(image.getpixel((32, 24)), ART)

    def test_alignment_scales_about_center_before_offset(self):
        self.spec["align"] = {"scale": 1.5, "offset": [0.2, -0.1]}
        self.run_blend()
        with Image.open(self.output) as image:
            # (64, 60) relative to (80, 60), scaled by 1.5 and moved by (32, -12).
            self.assertEqual(image.getpixel((88, 48)), PATCH)
            self.assertEqual(image.getpixel((64, 60)), PHOTO)

    def test_exif_rotation_precedes_geometry_checks(self):
        exif = Image.Exif()
        exif[274] = 6
        rotated = self.source.transpose(Image.Transpose.ROTATE_90)
        rotated.save(self.assets / "photo.png", exif=exif)
        self.run_blend()
        with Image.open(self.output) as image:
            self.assertEqual(image.size, self.source.size)
            self.assertEqual(image.getpixel((64, 60)), PATCH)

    def test_invalid_regions_or_missing_source_coverage_fail_before_writing(self):
        valid = self.spec
        for invalid in [
            {"regions": []},
            {"regions": [dict(self.region, points=[[0, 0], [1, 1]])]},
            {"regions": [dict(self.region, feather=-0.1)]},
            {"align": {"scale": 1, "offset": [0.4, 0]}},
        ]:
            with self.subTest(invalid=invalid):
                self.spec = valid | invalid
                self.run_blend(success=False)
                self.assertFalse(self.output.exists())

    def test_mismatched_aspect_is_rejected(self):
        Image.new("RGB", (120, 160), ART).save(self.assets / "art.png")
        self.run_blend(success=False)
        self.assertFalse(self.output.exists())

    def test_existing_files_are_never_replaced(self):
        self.output.write_bytes(b"existing")
        for target in [self.output, self.assets / "photo.png"]:
            with self.subTest(target=target):
                before = target.read_bytes()
                self.run_blend(output=target, success=False)
                self.assertEqual(target.read_bytes(), before)
