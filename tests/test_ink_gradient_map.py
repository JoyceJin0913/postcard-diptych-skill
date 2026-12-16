"""Exercise the editable photo-weight map through the CLI with synthetic images."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "photo-ink-wash" / "scripts" / "blend.py"
SIZE = (80, 40)
PHOTO, ART = (255, 0, 0), (0, 0, 255)


def rectangle(left, right, **options):
    return {
        "points": [[left, 0], [right, 0], [right, 1], [left, 1]],
        "feather": 0,
        **options,
    }


class InkGradientMapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.map_path = self.root / "map.png"
        self.output = self.root / "result.png"
        Image.new("RGB", SIZE, PHOTO).save(self.root / "photo.png")
        self.spec = {"photo": "photo.png", "regions": [rectangle(0.25, 0.75)]}

    def add_art(self):
        Image.new("RGB", SIZE, ART).save(self.root / "art.png")
        self.spec["art"] = "art.png"

    def run_blend(self, *args, success=True):
        plan = self.root / "scene.json"
        plan.write_text(json.dumps(self.spec), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, SCRIPT, "--spec", plan, *args],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)

    def test_map_before_art_and_hand_edits_with_or_without_regions(self):
        size_args = ("--long-edge", "40")
        self.run_blend("--map-only", self.map_path, *size_args)
        with Image.open(self.map_path) as generated:
            self.assertEqual((generated.format, generated.mode, generated.size), ("PNG", "L", (40, 20)))
            edited = generated.copy()
        self.assertEqual(edited.getpixel((3, 10)), 0)
        self.assertEqual(edited.getpixel((20, 10)), 255)
        # Reverse both sides of the original boundary and add a one-pixel transition.
        edited.putpixel((3, 10), 255)
        edited.putpixel((20, 10), 0)
        edited.putpixel((21, 10), 128)
        edited.save(self.map_path)

        self.add_art()
        for keep_regions in (True, False):
            with self.subTest(keep_regions=keep_regions):
                if not keep_regions:
                    del self.spec["regions"]
                output = self.root / f"result-{keep_regions}.png"
                self.run_blend("--map-input", self.map_path, "--output", output, *size_args)
                with Image.open(output) as result:
                    self.assertEqual(result.size, edited.size)
                    self.assertEqual(result.getpixel((3, 10)), PHOTO)
                    self.assertEqual(result.getpixel((20, 10)), ART)
                    self.assertEqual(result.getpixel((21, 10)), (128, 0, 127))

    def test_overlapping_weights_take_the_maximum(self):
        self.spec["regions"] = [
            rectangle(0, 0.6, weight=0.5),
            rectangle(0.4, 0.8, weight=0.25),
            rectangle(0.9, 1, weight=1),
        ]
        self.run_blend("--map-only", self.map_path)
        with Image.open(self.map_path) as weights:
            self.assertEqual(weights.getpixel((10, 20)), 128)
            self.assertEqual(weights.getpixel((40, 20)), 128)
            self.assertEqual(weights.getpixel((55, 20)), 64)
            self.assertEqual(weights.getpixel((77, 20)), 255)

    def test_invalid_weights(self):
        for weight in (-0.1, 0, 1.01, True):
            with self.subTest(weight=weight):
                self.spec["regions"][0]["weight"] = weight
                self.run_blend("--map-only", self.map_path, success=False)
                self.assertFalse(self.map_path.exists())

    def test_diagonal_fade_uses_canvas_distances_and_clamps_at_both_ends(self):
        # Fade from pixel (60, 30) to (20, 10) on the 80 x 40 canvas.
        fade = [[60 / 79, 30 / 39], [20 / 79, 10 / 39]]
        self.spec["regions"] = [rectangle(0, 1, weight=0.5, fade=fade)]
        self.run_blend("--map-only", self.map_path)
        with Image.open(self.map_path) as weights:
            self.assertAlmostEqual(weights.getpixel((70, 35)), 128, delta=1)
            self.assertAlmostEqual(weights.getpixel((50, 25)), 96, delta=1)
            # Both points project to the midpoint of the diagonal.
            for point in [(40, 20), (45, 10)]:
                self.assertAlmostEqual(weights.getpixel(point), 64, delta=1)
            self.assertAlmostEqual(weights.getpixel((30, 15)), 32, delta=1)
            self.assertAlmostEqual(weights.getpixel((10, 5)), 0, delta=1)

    def test_short_diagonal_reaches_black_at_its_endpoint(self):
        self.spec["regions"] = [rectangle(0, 1, fade=[[0, 0], [1 / 79, 1 / 39]])]
        self.run_blend("--map-only", self.map_path)
        with Image.open(self.map_path) as weights:
            self.assertEqual(weights.getpixel((1, 1)), 0)

    def test_fade_preserves_overlapping_white_core(self):
        self.spec["regions"] = [
            rectangle(0.4, 0.6),
            rectangle(0, 1, fade=[[0, 0.5], [1, 0.5]]),
        ]
        self.run_blend("--map-only", self.map_path)
        with Image.open(self.map_path) as weights:
            self.assertEqual(weights.getpixel((40, 20)), 255)
            self.assertTrue(0 < weights.getpixel((60, 20)) < 128)

    def test_fade_requires_distinct_points_inside_canvas(self):
        for fade in [
            [[0.5, 0.5], [0.5, 0.5]],
            [[-0.1, 0], [1, 0]],
            [[0, 0], [1, 1.1]],
        ]:
            with self.subTest(fade=fade):
                self.spec["regions"][0]["fade"] = fade
                self.run_blend("--map-only", self.map_path, success=False)
                self.assertFalse(self.map_path.exists())

    def test_invalid_maps_do_not_fall_back_to_regions(self):
        self.add_art()
        for mode, size, options in [
            ("L", (40, 20), {}),
            ("RGB", SIZE, {}),
            ("LA", SIZE, {}),
            ("L", SIZE, {"transparency": 128}),
        ]:
            with self.subTest(mode=mode, size=size, options=options):
                Image.new(mode, size, 128).save(self.map_path, **options)
                self.run_blend("--map-input", self.map_path, "--output", self.output, success=False)
                self.assertFalse(self.output.exists())

    def test_map_only_rejects_conflicting_flags_before_writing(self):
        self.add_art()
        existing = self.root / "approved.png"
        Image.new("L", SIZE, 128).save(existing)
        for flag, path in [("--output", self.output), ("--mask", self.output), ("--map-input", existing)]:
            with self.subTest(flag=flag):
                self.run_blend("--map-only", self.map_path, flag, path, success=False)
                self.assertFalse(self.map_path.exists())
                self.assertFalse(self.output.exists())

    def test_map_cannot_take_the_path_reserved_for_future_art(self):
        self.spec["art"] = self.map_path.name
        self.run_blend("--map-only", self.map_path, success=False)
        self.assertFalse(self.map_path.exists())

    def test_map_cannot_be_overwritten_by_either_step(self):
        self.add_art()
        Image.new("L", SIZE, 128).save(self.map_path)
        before = self.map_path.read_bytes()
        self.run_blend("--map-only", self.map_path, success=False)
        self.assertEqual(self.map_path.read_bytes(), before)
        self.run_blend("--map-input", self.map_path, "--output", self.map_path, success=False)
        self.assertEqual(self.map_path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
