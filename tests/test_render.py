"""Meaningful renderer checks using synthetic images, never personal photos."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image, ImageChops, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "postcard-diptych" / "scripts" / "render.py"
MODULE_SPEC = importlib.util.spec_from_file_location("postcard_renderer", SCRIPT)
renderer = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(renderer)


class RendererTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        source = Image.new("RGB", (100, 60), (25, 115, 180))
        for x in range(50):
            for y in range(60):
                source.putpixel((x, y), (190, 70 + y, 35))
        source.save(self.directory / "source.png")

    def tearDown(self):
        self.temporary.cleanup()

    def spec(self):
        return {
            "version": 1,
            "canvas": {"width": 240, "height": 320, "color": "#f5f0e8", "grain": 0.5, "seed": 12},
            "fonts": {},
            "layers": [
                {"id": "card", "type": "rect", "box": [0.1, 0.1, 0.8, 0.6], "fill": "#ffffff",
                 "radius": 3, "stroke": "#cccccc", "stroke_width": 1,
                 "shadow": {"blur": 3, "offset": [2, 2], "color": "#000000", "opacity": 0.12}},
                {"id": "photo", "type": "photo", "box": [0.15, 0.15, 0.7, 0.3],
                 "path": "source.png", "fit": "cover", "focus": [0.5, 0.5],
                 "filter": {"preset": "none", "strength": 1, "seed": 21}},
                {"id": "caption", "type": "text", "box": [0.15, 0.5, 0.7, 0.12],
                 "text": "Summer walk", "font_size": 14, "color": "#812b2c", "align": "center"},
            ],
        }

    def run_cli(self, *arguments, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, arguments)],
                              cwd=cwd, capture_output=True, text=True)

    def write_spec(self, spec, name="page.json"):
        path = self.directory / name
        path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        return path

    def test_deterministic_grain_filter_and_png(self):
        spec = self.spec()
        spec["layers"][1]["filter"]["preset"] = "instant"
        first = renderer.render_spec(spec, base_dir=self.directory)
        second = renderer.render_spec(spec, base_dir=self.directory)
        self.assertEqual(first.tobytes(), second.tobytes())
        self.assertEqual(first.size, (240, 320))
        first.save(self.directory / "first.png")
        second.save(self.directory / "second.png")
        self.assertEqual((self.directory / "first.png").read_bytes(),
                         (self.directory / "second.png").read_bytes())

    def test_filter_changes_only_its_photo_and_zero_strength_is_exact(self):
        original_spec = self.spec()
        changed_spec = deepcopy(original_spec)
        changed_spec["layers"][1]["filter"]["preset"] = "instant"
        original = renderer.render_spec(original_spec, base_dir=self.directory)
        changed = renderer.render_spec(changed_spec, base_dir=self.directory)
        diff = ImageChops.difference(original, changed).convert("RGB")
        bounds = diff.getbbox()
        self.assertIsNotNone(bounds)
        self.assertGreaterEqual(bounds[0], 36)
        self.assertGreaterEqual(bounds[1], 48)
        self.assertLessEqual(bounds[2], 204)
        self.assertLessEqual(bounds[3], 144)
        changed_spec["layers"][1]["filter"]["strength"] = 0
        zero = renderer.render_spec(changed_spec, base_dir=self.directory)
        self.assertEqual(original.tobytes(), zero.tobytes())

    def test_text_edit_is_local_and_does_not_change_photo(self):
        spec = self.spec()
        first = renderer.render_spec(spec, base_dir=self.directory)
        spec["layers"][2]["text"] = "Winter walk"
        second = renderer.render_spec(spec, base_dir=self.directory)
        bounds = ImageChops.difference(first, second).convert("RGB").getbbox()
        self.assertIsNotNone(bounds)
        self.assertGreaterEqual(bounds[0], 36)
        self.assertGreaterEqual(bounds[1], 160)
        self.assertLessEqual(bounds[2], 204)
        self.assertLessEqual(bounds[3], 198)
        self.assertEqual(first.crop((36, 48, 204, 144)).tobytes(),
                         second.crop((36, 48, 204, 144)).tobytes())

    def test_relative_paths_work_from_an_unrelated_cwd_and_scale(self):
        path = self.write_spec(self.spec())
        output = self.directory / "output.png"
        with tempfile.TemporaryDirectory() as unrelated:
            result = self.run_cli("--spec", path, "--output", output, "--scale", 2, cwd=unrelated)
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(output) as image:
            self.assertEqual(image.size, (480, 640))

    def test_invalid_bounds_and_text_overflow_fail(self):
        spec = self.spec()
        spec["layers"][0]["box"] = [0.9, 0, 0.2, 0.3]
        with self.assertRaisesRegex(renderer.RenderError, "stay inside"):
            renderer.validate_spec(spec, base_dir=self.directory)
        spec = self.spec()
        spec["layers"][2].update(text="This text cannot fit", font_size=30,
                                  box=[0.1, 0.8, 0.1, 0.01])
        with self.assertRaisesRegex(renderer.RenderError, "text overflow"):
            renderer.validate_spec(spec, base_dir=self.directory)

    def test_missing_assets_fonts_and_implicit_non_ascii_fail_clearly(self):
        spec = self.spec()
        spec["layers"][1]["path"] = "missing.png"
        with self.assertRaisesRegex(renderer.RenderError, "photo.*file not found"):
            renderer.validate_spec(spec, base_dir=self.directory)
        spec = self.spec()
        spec["fonts"] = {"song": "missing.ttf"}
        with self.assertRaisesRegex(renderer.RenderError, "fonts.song file not found"):
            renderer.validate_spec(spec, base_dir=self.directory)
        spec = self.spec()
        spec["layers"][2]["text"] = "山间漫步"
        with self.assertRaisesRegex(renderer.RenderError, "non-ASCII.*explicit font"):
            renderer.validate_spec(spec, base_dir=self.directory)

    def test_explicit_relative_font_is_loaded_and_missing_glyph_is_rejected(self):
        # Pillow's built-in font bytes make this test independent of host fonts.
        font_data = ImageFont.load_default().path.getvalue()
        (self.directory / "latin.ttf").write_bytes(font_data)
        spec = self.spec()
        spec["fonts"] = {"latin": "latin.ttf"}
        spec["layers"][2]["font"] = "latin"
        renderer.validate_spec(spec, base_dir=self.directory)
        spec["layers"][2]["text"] = "山间漫步"
        with self.assertRaisesRegex(renderer.RenderError, "font lacks glyph"):
            renderer.validate_spec(spec, base_dir=self.directory)

    def test_font_collection_index_reaches_preflight_and_render_loader(self):
        font = ImageFont.load_default(size=14)
        path = self.directory / "collection.ttc"
        path.write_bytes(font.path.getvalue())
        spec = self.spec()
        spec["fonts"] = {"song": {"path": path.name, "index": 6}}
        spec["layers"][2]["font"] = "song"
        with mock.patch.object(renderer.ImageFont, "truetype", return_value=font) as loader:
            renderer.render_spec(spec, base_dir=self.directory)
        self.assertGreaterEqual(loader.call_count, 2)
        self.assertTrue(all(call.kwargs.get("index") == 6 for call in loader.call_args_list))
        self.assertTrue(all(call.args[0] == str(path.resolve()) for call in loader.call_args_list))

    def test_font_object_defaults_to_zero_and_protects_font_source(self):
        path = self.directory / "latin.ttf"
        font_data = ImageFont.load_default().path.getvalue()
        path.write_bytes(font_data)
        spec = self.spec()
        spec["fonts"] = {"latin": {"path": path.name}}
        spec["layers"][2]["font"] = "latin"
        object_image = renderer.render_spec(spec, base_dir=self.directory)
        string_spec = deepcopy(spec)
        string_spec["fonts"]["latin"] = path.name
        self.assertEqual(object_image.tobytes(),
                         renderer.render_spec(string_spec, base_dir=self.directory).tobytes())
        spec_path = self.write_spec(spec)
        result = self.run_cli("--spec", spec_path, "--output", path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("overwrite a source", result.stderr)
        self.assertEqual(path.read_bytes(), font_data)

    def test_invalid_font_collection_indices_fail_clearly(self):
        path = self.directory / "latin.ttf"
        path.write_bytes(ImageFont.load_default().path.getvalue())
        spec = self.spec()
        for invalid in (-1, 1.5, True, "6"):
            with self.subTest(index=invalid):
                spec["fonts"] = {"latin": {"path": path.name, "index": invalid}}
                with self.assertRaisesRegex(renderer.RenderError, "fonts.latin.index"):
                    renderer.validate_spec(spec, base_dir=self.directory)
        spec["fonts"] = {"latin": {"path": path.name, "index": 9999}}
        with self.assertRaisesRegex(renderer.RenderError, "index 9999.*collection index"):
            renderer.validate_spec(spec, base_dir=self.directory)

    def test_exif_orientation_is_applied_before_fitting(self):
        source = Image.new("RGB", (80, 40), "blue")
        source.paste("red", (0, 0, 40, 40))
        exif = Image.Exif()
        exif[274] = 6  # Stored landscape pixels, displayed 90 degrees clockwise.
        source.save(self.directory / "oriented.jpg", exif=exif, quality=100, subsampling=0)
        spec = {"version": 1, "canvas": {"width": 40, "height": 80}, "layers": [
            {"id": "photo", "type": "photo", "box": [0, 0, 1, 1], "path": "oriented.jpg"}]}
        image = renderer.render_spec(spec, base_dir=self.directory)
        self.assertGreater(image.getpixel((20, 10))[0], 240)
        self.assertLess(image.getpixel((20, 10))[2], 15)
        self.assertGreater(image.getpixel((20, 70))[2], 240)

    def test_contain_preserves_whole_photo_and_source_file(self):
        source_path = self.directory / "source.png"
        before = source_path.read_bytes()
        spec = {"version": 1, "canvas": {"width": 100, "height": 100, "color": "white"},
                "layers": [{"id": "photo", "type": "photo", "box": [0, 0, 1, 1],
                            "path": "source.png", "fit": "contain"}]}
        image = renderer.render_spec(spec, base_dir=self.directory)
        self.assertEqual(image.getpixel((50, 5)), (255, 255, 255, 255))
        self.assertEqual(image.getpixel((10, 50))[:3], (190, 100, 35))
        self.assertEqual(source_path.read_bytes(), before)

    def test_cover_crop_roundoff_never_escapes_source_boundaries(self):
        # These source/slot dimensions reproduced a negative crop offset in
        # the full synthetic demo: dividing by scale can exceed a source edge.
        Image.new("RGB", (850, 1200), "teal").save(self.directory / "portrait.jpg")
        spec = {"version": 1, "canvas": {"width": 1080, "height": 1440}, "layers": [
            {"id": "instant", "type": "photo", "path": "portrait.jpg",
             "box": [0.157, 0.160, 0.183, 0.184], "focus": [0.52, 0.65]},
            {"id": "portrait", "type": "photo", "path": "portrait.jpg",
             "box": [0.084, 0.487, 0.410, 0.416], "focus": [0.5, 0.5]}]}
        self.assertEqual(renderer.render_spec(spec, base_dir=self.directory).size, (1080, 1440))

    def test_validate_only_writes_nothing_and_output_cannot_overwrite_photo(self):
        path = self.write_spec(self.spec())
        output = self.directory / "not-created" / "page.png"
        result = self.run_cli("--spec", path, "--validate-only", "--output", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(output.parent.exists())
        original = (self.directory / "source.png").read_bytes()
        result = self.run_cli("--spec", path, "--output", self.directory / "source.png")
        self.assertEqual(result.returncode, 2)
        self.assertIn("overwrite a source", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(original, (self.directory / "source.png").read_bytes())

    def test_batch_exports_in_order_and_preflights_before_writing(self):
        first = self.write_spec(self.spec(), "one.json")
        second = self.write_spec(self.spec(), "two.json")
        manifest = self.directory / "batch.json"
        manifest.write_text(json.dumps([first.name, second.name]), encoding="utf-8")
        output_dir = self.directory / "exports"
        result = self.run_cli("--batch", manifest, "--output-dir", output_dir)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((output_dir / "one.png").is_file())
        self.assertTrue((output_dir / "two.png").is_file())
        self.assertLess(result.stdout.index("one.png"), result.stdout.index("two.png"))
        manifest.write_text(json.dumps([first.name, "missing.json"]), encoding="utf-8")
        bad_output_dir = self.directory / "must-not-exist"
        result = self.run_cli("--batch", manifest, "--output-dir", bad_output_dir)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(bad_output_dir.exists())


if __name__ == "__main__":
    unittest.main()
