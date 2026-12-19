import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageFont

SKILL = Path(__file__).resolve().parents[1] / "skills" / "daydream-journal"
module = importlib.util.spec_from_file_location("journal_render", SKILL / "scripts/render.py")
journal = importlib.util.module_from_spec(module)
module.loader.exec_module(journal)


class DaydreamJournalTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        colors = {"hero": "#1641bc", "scene": "#18ac72", "detail": "#cf236f"}
        self.photos = {key: f"{key}.png" for key in colors}
        for key, color in colors.items():
            Image.new("RGB", (120, 90), color).save(self.root / self.photos[key])
        (self.root / "face.ttf").write_bytes(ImageFont.load_default(size=32).path.getvalue())
        art = Image.new("RGBA", (100, 100))
        art.paste("lime", (15, 15, 85, 85))
        art.save(self.root / "wish.png")
        self.spec = {
            "photos": self.photos, "slots": {k: {"source": k} for k in colors},
            "bubble": {"font": "face.ttf", "lines": ["Sail"]}, "text": {},
        }

    def test_unplaced_photos_vote_once_regardless_of_resolution_or_order(self):
        original = journal.palette(self.root, self.photos)
        for key in ("ground", "paper", "ink", "accent", "light"):
            self.assertRegex(original[key], r"^#[a-fA-F0-9]{6}$")
        for i in range(8):
            name = f"unused-{i}.png"
            Image.new("RGB", (64, 64), (230, 110+i, 20)).save(self.root / name)
            self.photos[name] = name
        warm = journal.palette(self.root, self.photos)
        self.assertNotEqual(original["accent"], warm["accent"])
        Image.new("RGB", (1500, 900), "#1641bc").save(self.root / "hero.png")
        for i in range(10):
            copy = f"copy-{i}.png"
            shutil.copyfile(self.root / "hero.png", self.root / copy)
            self.photos[copy] = copy
        self.assertEqual(warm, journal.palette(self.root, dict(reversed(self.photos.items()))))

    def test_neutrals_stay_neutral(self):
        for i, name in enumerate(self.photos.values()):
            Image.new("L", (95, 72), i*110).save(self.root / name)
        for color in journal.palette(self.root, self.photos).values():
            self.assertEqual(len(set(ImageColor.getrgb(color))), 1)

    def test_accent_reaches_star_and_lettering_stays_on_its_own_layers(self):
        self.spec["palette"] = {"accent": "#dd1842"}
        self.spec["text"] = {
            "title": {"lines": ["Drift"]},
            "arc": {"lines": ["Shall we sail?", "Just for today."]},
            "poem": {"lines": ["I took the wind", "out for a walk."]},
            "caption": {"lines": ["It took me home."]},
        }
        layers = journal.compose(self.root, self.spec)
        self.assertEqual(layers["bottom"].getpixel((1208, 432)), (221, 24, 66))
        for role in self.spec["text"]:
            self.assertIsNotNone(layers[role].getbbox())
        self.assertEqual(layers["title"].size, journal.CANVAS)
        self.assertGreater(layers["title"].getbbox()[3], journal.TOP[1])

    def test_cards_and_local_bubble_revisions(self):
        x, y, w, h = 795, 518, 936, 482
        self.spec["bubble"]["box"] = [x, y, w, h]
        before = journal.compose(self.root, self.spec)
        self.assertEqual(before["pair"].size, (2430, 3240))
        for card in ("top", "bottom"):
            self.assertEqual(before[card].size, (2142, 1206))
        for role, px, py, channel in [("top", 1820, 900, 2), ("bottom", 325, 470, 1),
                                      ("bottom", 1680, 680, 0)]:
            rgb = before[role].getpixel((px, py))[:3]
            self.assertEqual(rgb.index(max(rgb)), channel)
            offset = 405 if role == "top" else 1704
            self.assertEqual(before["pair"].getpixel((144+px, offset+py))[:3], rgb)

        for content in ({"lines": ["Fly"], "font": "face.ttf"}, {"art": "wish.png"}):
            self.spec["bubble"] = {"box": [x, y, w, h], **content}
            after = journal.compose(self.root, self.spec)
            bottom_diff = ImageChops.difference(before["bottom"], after["bottom"])
            self.assertIsNone(bottom_diff.getbbox(alpha_only=False))
            for key, dx, dy in [("top", 0, 0), ("pair", 144, 405)]:
                diff = ImageChops.difference(before[key], after[key]).getbbox(alpha_only=False)
                self.assertIsNotNone(diff)
                left, top, right, bottom = diff
                self.assertTrue(dx+x <= left < right <= dx+x+w)
                self.assertTrue(dy+y <= top < bottom <= dy+y+h)
        # A changed cloud alone would also pass the bounds check. Verify the art itself.
        area = after["top"].crop((x, y, x+w, y+h))
        green = ImageChops.subtract(area.getchannel("G"), area.getchannel("R"))
        self.assertGreater(green.getextrema()[1], 150)

    def test_tail_direction_preserves_art_and_full_sticker_has_no_second_cloud(self):
        colors = journal.palette(self.root, self.photos)
        image = Image.new("RGBA", (100, 100))
        image.paste("red", (10, 10, 50, 90))
        image.paste("blue", (50, 10, 90, 90))
        image.save(self.root / "flag.png")
        for tail, center in [("right", 300), ("left", 500)]:
            item = {"art": "flag.png", "box": [0, 0, 800, 500], "tail": tail}
            layer = journal.thought(self.root, item, colors)
            self.assertEqual(layer.getpixel((center-40, 225))[:3], (255, 0, 0))
            self.assertEqual(layer.getpixel((center+40, 225))[:3], (0, 0, 255))
        item = {"sticker": "flag.png", "box": [0, 0, 100, 100]}
        sticker = journal.thought(self.root, item, colors)
        self.assertEqual(sticker.getbbox(), (10, 10, 90, 90))

    def test_invalid_bubbles_and_repeated_sources(self):
        colors = journal.palette(self.root, self.photos)
        for fields in [{"lines": []}, {"lines": [" "]}, {"lines": ["Fly"], "art": "wish.png"},
                       {"lines": ["W"*120]}, {"lines": ["海"]},
                       {"lines": ["Fly"], "box": [1720, 95, 936, 482]}]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                journal.thought(self.root, {"font": "face.ttf", **fields}, colors)
        self.spec["bubble"] = {"art": "wish.png"}
        shutil.copyfile(self.root / "hero.png", self.root / "scene.png")
        with self.assertRaises(ValueError):
            journal.compose(self.root, self.spec)
