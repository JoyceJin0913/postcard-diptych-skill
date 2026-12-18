import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

SKILL = Path(__file__).resolve().parents[1] / "skills" / "city-postcard-diptych"
module = importlib.util.spec_from_file_location("city_render", SKILL / "scripts/render.py")
city = importlib.util.module_from_spec(module)
module.loader.exec_module(city)


class CityPostcardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.spec = json.loads((SKILL / "assets/layout.example.json").read_text())
        self.spec.pop("title")
        self.spec.pop("caption")
        for i, key in enumerate(self.spec["photos"]):
            name = f"{i}.png"
            self.spec["photos"][key] = name
            Image.new("RGB", (148, 100), (30 + 20*i, 135, 175)).save(self.root / name)
        plate = Image.new("RGB", (148, 100), "black")
        plate.paste("white", (74, 0, 148, 100))
        plate.save(self.root / "4.png")
        self.spec["backdrop"].pop("crop")
        self.spec["backdrop"]["blur"] = 18
        self.spec["panel"]["file"] = "panel.png"
        Image.new("RGBA", (37, 50), (20, 80, 58, 180)).save(self.root / "panel.png")
        self.spec["cutout"]["file"] = "boat.png"
        cut = Image.new("RGBA", (450, 200))
        ImageDraw.Draw(cut).ellipse((240, 10, 440, 180), fill="gold")
        cut.save(self.root / "boat.png")

    def test_layout_blurs_only_backdrop_and_centers_visible_cutout(self):
        result = city.compose(self.root, self.spec)
        self.assertEqual(result["pair"].size, (2172, 2896))
        self.assertEqual(result["top"].size, (1776, 1200))
        bottom = result["bottom"]
        self.assertEqual(bottom.size, (1776, 1200))
        self.assertTrue(0 < bottom.getpixel((870, 100))[0] < 255)
        self.assertEqual(bottom.getpixel((77, 350)), (0, 0, 0))
        self.assertEqual(bottom.getpixel((78, 350)), (50, 135, 175))
        for xy in [(530, 650), (630, 585), (630, 710), (590, 652)]:
            self.assertEqual(bottom.getpixel(xy), (255, 215, 0))

    def test_panel_keeps_off_center_art_and_empty_center(self):
        art = Image.new("RGBA", (37, 50))
        art.paste("navy", (2, 18, 10, 32))
        art.save(self.root / "panel.png")
        pure = city.compose(self.root, self.spec)["top"]
        self.assertEqual(pure.getpixel((888 + 144, 600)), (0, 0, 128))
        self.assertEqual(pure.getpixel((888 + 444, 600)), (255, 242, 221))

        # A declared source tracks an existing inset and never adds a central copy.
        self.spec["photos"]["extra"] = "extra.png"
        Image.new("RGB", (7, 7), "gold").save(self.root / "extra.png")
        self.spec["panel"]["source"] = "extra"
        with Image.open(self.root / "extra.png") as inset:
            art.paste(inset, (25, 22))
        art.save(self.root / "panel.png")
        mixed = city.compose(self.root, self.spec)["top"]
        self.assertEqual(mixed.getpixel((888 + 672, 600)), (255, 215, 0))
        self.assertEqual(mixed.getpixel((888 + 444, 600)), (255, 242, 221))

    def test_same_photo_under_different_filename(self):
        shutil.copyfile(self.root / "0.png", self.root / "4.png")
        with self.assertRaisesRegex(ValueError, "Repeated photo"):
            city.check_sources(self.root, self.spec)

    def test_derived_roles_count_as_use(self):
        for role in ["panel", "cutout"]:
            self.spec[role]["source"] = "train"
            with self.assertRaisesRegex(ValueError, "Repeated photo"):
                city.check_sources(self.root, self.spec)
            del self.spec[role]["source"]

    def test_only_two_tiles(self):
        item = self.spec["cutout"]
        item.update(width=0.10, offset=[0, 70])
        with self.assertRaisesRegex(ValueError, "upper"):
            city.place_cutout(self.root, item)

    def test_unblurred_plate_is_rejected(self):
        self.spec["backdrop"]["blur"] = 0
        with self.assertRaisesRegex(ValueError, "blur"):
            city.compose(self.root, self.spec)

    def test_whole_set_has_equal_weight_and_ignores_duplicates(self):
        Image.new("RGB", (600, 300), "white").save(self.root / "wide.png")
        Image.new("RGB", (30, 70), "black").save(self.root / "tall.png")
        colors = city.swatches(self.root, {"a": "wide.png", "b": "tall.png", "c": "wide.png"})
        self.assertEqual(dict(colors), {"#FFFFFF": 50.0, "#000000": 50.0})
