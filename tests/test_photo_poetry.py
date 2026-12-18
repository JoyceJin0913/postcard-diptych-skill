import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageFont

SKILL = Path(__file__).resolve().parents[1] / "skills" / "photo-poetry-diptych"
module = importlib.util.spec_from_file_location("poetry_render", SKILL / "scripts/render.py")
poetry = importlib.util.module_from_spec(module)
module.loader.exec_module(poetry)


class PhotoPoetryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.colors = {
            "backdrop": "#245885", "first": "#296DA8", "second": "#418EC1",
            "hero": "#3976BE", "feature": "#196498",
            "portrait": "#207BB4", "detail": "#3C8BEC",
        }
        photos = {role: f"{role}.png" for role in self.colors}
        for role, color in self.colors.items():
            Image.new("RGB", (160, 160), color).save(self.root / photos[role])
        self.spec = {"photos": photos, "slots": {k: {"source": k} for k in photos},
                     "text": {}}

    def test_palette_includes_unplaced_shots_without_weighting_copies(self):
        photos = self.spec["photos"]
        cool = poetry.palette(self.root, photos)
        for key in ("paper", "ink", "accent", "light"):
            self.assertRegex(cool[key], r"^#[a-fA-F0-9]{6}$")
        for i in range(10):
            name = f"extra-{i}.png"
            Image.new("RGB", (160, 160), (230, 95 + i * 3, 20)).save(self.root / name)
            photos[name] = name
        warm = poetry.palette(self.root, photos)
        self.assertNotEqual(cool["accent"], warm["accent"])
        for i in range(10):
            name = f"copy-{i}.png"
            shutil.copyfile(self.root / photos["first"], self.root / name)
            photos[name] = name
        self.assertEqual(warm, poetry.palette(self.root, photos))

    def test_black_and_white_plates_selective_color_and_inset_order(self):
        mask = Image.new("L", (160, 160))
        mask.paste(255, (0, 0, 80, 160))
        mask.save(self.root / "mask.png")
        self.spec["slots"]["feature"]["mask"] = "mask.png"
        result = poetry.compose(self.root, self.spec)
        self.assertEqual(result["pair"].size, (2520, 3360))
        top, bottom = result["top"], result["bottom"]
        for card in (top, bottom):
            self.assertEqual(card.size, (2016, 1512))
        for card, xy in [(top, (1350, 1050)), (bottom, (930, 700))]:
            rgb = card.getpixel(xy)[:3]
            self.assertEqual(len(set(rgb)), 1)
        for card, xy, role in [
            (top, (330, 1100), "second"),
            (bottom, (350, 700), "feature"),
            (bottom, (1540, 500), "portrait"),
            (bottom, (1470, 890), "detail"),  # Shared area, detail on top.
        ]:
            self.assertEqual(card.getpixel(xy)[:3], ImageColor.getrgb(self.colors[role]))

    def test_renamed_backdrop_cannot_double_as_an_inset(self):
        shutil.copyfile(self.root / "backdrop.png", self.root / "detail.png")
        with self.assertRaisesRegex(ValueError, "Repeated"):
            poetry.compose(self.root, self.spec)

    def test_only_poem_changes_and_missing_glyphs_fail_before_export(self):
        # Use Pillow's bundled Latin face in a temporary directory.
        font = self.root / "body.ttf"
        font.write_bytes(ImageFont.load_default(size=32).path.getvalue())
        text = self.spec["text"]
        text["poem"] = {"font": font.name, "lines": ["Night falls"]}
        text["note"] = {"font": font.name, "lines": ["Two tickets"]}
        before = poetry.compose(self.root, self.spec)
        text["poem"]["lines"] = ["Cae la noche"]
        after = poetry.compose(self.root, self.spec)
        bounds = ImageChops.difference(before["pair"], after["pair"]).getbbox()
        self.assertIsNotNone(bounds)
        x, y, right, bottom = bounds
        self.assertTrue(252+989 <= x < right <= 252+989+590)
        self.assertTrue(116+24 <= y < bottom <= 116+24+360)
        text["poem"]["lines"] = ["東京"]
        with self.assertRaisesRegex(ValueError, "lacks glyph"):
            poetry.typeset(self.root, "poem", text["poem"], {"light": "#ffffff"})
