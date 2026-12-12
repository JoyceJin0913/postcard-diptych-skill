#!/usr/bin/env python3
"""Render version-1 postcard layer specifications with Python 3 and Pillow.

Boxes and photo focus points use normalized coordinates. Font sizes, corner
radii, stroke widths, and shadow measurements use unscaled canvas pixels.
All asset paths resolve relative to the specification file, never the cwd.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
import tempfile
from typing import Any

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageEnhance
from PIL import ImageFilter, ImageFont, ImageOps


class RenderError(ValueError):
    """An actionable specification or asset error."""


def _number(value: Any, label: str, *, minimum: float | None = None,
            maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RenderError(f"{label} must be a number")
    value = float(value)
    if not math.isfinite(value):
        raise RenderError(f"{label} must be finite")
    if minimum is not None and value < minimum:
        raise RenderError(f"{label} must be at least {minimum:g}")
    if maximum is not None and value > maximum:
        raise RenderError(f"{label} must be at most {maximum:g}")
    return value


def _integer(value: Any, label: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise RenderError(f"{label} must be an integer")
    if minimum is not None and value < minimum:
        raise RenderError(f"{label} must be at least {minimum}")
    return value


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise RenderError(f"{label} must be an object")
    return value


def _color(value: Any, label: str) -> tuple[int, int, int, int]:
    try:
        if isinstance(value, str):
            return ImageColor.getcolor(value, "RGBA")
        if (isinstance(value, (list, tuple)) and len(value) in (3, 4)
                and all(isinstance(v, int) and not isinstance(v, bool)
                        and 0 <= v <= 255 for v in value)):
            return tuple(value) + ((255,) if len(value) == 3 else ())
    except ValueError:
        pass
    raise RenderError(f"{label} must be a valid color, such as '#f5f0e8'")


def _pair(value: Any, label: str, *, normalized: bool = False) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise RenderError(f"{label} must contain two numbers")
    return tuple(_number(v, label, minimum=0 if normalized else None,
                         maximum=1 if normalized else None) for v in value)


def _path(value: Any, base_dir: Path, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise RenderError(f"{label} must be a nonempty file path")
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base_dir / path
    path = path.resolve()
    if not path.is_file():
        raise RenderError(f"{label} file not found: {path}")
    return path


def _font_reference(value: Any, base_dir: Path, label: str) -> tuple[Path, int]:
    if isinstance(value, dict):
        index = _integer(value.get("index", 0), f"{label}.index", minimum=0)
        return _path(value.get("path"), base_dir, f"{label}.path"), index
    return _path(value, base_dir, label), 0


def _load_font(path: Path, index: int, size: int, label: str) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(path), size, index=index)
    except (OSError, ValueError, OverflowError) as error:
        raise RenderError(
            f"{label} cannot load font {path} at index {index}: {error}; "
            "check the font file and collection index"
        ) from error


def _box(value: Any, size: tuple[int, int], label: str) -> tuple[int, int, int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        raise RenderError(f"{label} must be [x, y, width, height]")
    x, y, w, h = [_number(v, label, minimum=0, maximum=1) for v in value]
    if w <= 0 or h <= 0 or x + w > 1 + 1e-9 or y + h > 1 + 1e-9:
        raise RenderError(f"{label} must have positive size and stay inside the canvas")
    left, top = round(x * size[0]), round(y * size[1])
    right, bottom = round((x + w) * size[0]), round((y + h) * size[1])
    if right <= left or bottom <= top:
        raise RenderError(f"{label} is smaller than one output pixel")
    return left, top, right, bottom


def _derived_seed(seed: int, layer_id: str) -> int:
    digest = hashlib.sha256(f"{seed}:{layer_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _grain(image: Image.Image, amplitude: int, seed: int) -> Image.Image:
    if amplitude <= 0:
        return image.copy()
    rng = random.Random(seed)
    noise = Image.frombytes("L", image.size, rng.randbytes(image.width * image.height))
    noise = noise.point([round(i * 2 * amplitude / 255) for i in range(256)])
    alpha = image.getchannel("A")
    rgb = ImageChops.add(image.convert("RGB"), noise.convert("RGB"),
                         offset=-amplitude)
    rgb.putalpha(alpha)
    return rgb


def _instant(image: Image.Image, strength: float, seed: int) -> Image.Image:
    if strength == 0:
        return image.copy()
    original = image.convert("RGB")
    treated = ImageEnhance.Color(original).enhance(0.82)
    treated = ImageEnhance.Contrast(treated).enhance(0.94)
    treated = ImageEnhance.Brightness(treated).enhance(1.025)
    treated = Image.blend(treated, Image.new("RGB", image.size, (248, 226, 196)), 0.045)
    treated.putalpha(image.getchannel("A"))
    treated = _grain(treated, 4, seed)
    return Image.blend(image, treated, strength)


def _line_width(line: str, font: ImageFont.FreeTypeFont, tracking: float) -> float:
    if not line:
        return 0
    if tracking == 0:
        return float(font.getlength(line))
    return sum(float(font.getlength(char)) for char in line) + tracking * (len(line) - 1)


def _wrap(text: str, font: ImageFont.FreeTypeFont, tracking: float,
          width: int, label: str) -> list[str]:
    """Preserve paragraphs; prefer word breaks, and split long/CJK words."""
    lines: list[str] = []
    for paragraph in text.expandtabs(4).split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for char in paragraph:
            candidate = current + char
            if _line_width(candidate, font, tracking) <= width + 1e-6:
                current = candidate
                continue
            if not current:
                raise RenderError(f"{label} text overflow: character {char!r} exceeds box width")
            # Keep English words together where a previous space permits it.
            break_at = current.rfind(" ")
            if char != " " and break_at > 0:
                lines.append(current[:break_at].rstrip())
                current = current[break_at + 1:] + char
                if _line_width(current, font, tracking) > width + 1e-6:
                    raise RenderError(f"{label} text overflow: word exceeds box width")
            else:
                lines.append(current.rstrip())
                current = "" if char == " " else char
                if current and _line_width(current, font, tracking) > width + 1e-6:
                    raise RenderError(f"{label} text overflow: character {char!r} exceeds box width")
        lines.append(current.rstrip())
    return lines


def _check_glyphs(text: str, font: ImageFont.FreeTypeFont, label: str) -> None:
    missing = font.getmask("\U0010ffff")
    signature = (missing.size, bytes(missing))
    for char in set(text):
        if char.isspace():
            continue
        mask = font.getmask(char)
        if (mask.size, bytes(mask)) == signature:
            raise RenderError(f"{label} font lacks glyph {char!r} (U+{ord(char):04X})")


def _text_geometry(layer: dict[str, Any], font: ImageFont.FreeTypeFont,
                   font_size: int, scale: float, label: str) -> dict[str, Any]:
    text = layer.get("text")
    if not isinstance(text, str):
        raise RenderError(f"{label}.text must be a string")
    if any(ord(c) < 32 and c not in "\n\t\r" for c in text):
        raise RenderError(f"{label}.text contains unsupported control characters")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    align = layer.get("align", "left")
    if align not in ("left", "center", "right"):
        raise RenderError(f"{label}.align must be left, center, or right")
    line_height = _number(layer.get("line_height", 1.2), f"{label}.line_height", minimum=0.01)
    tracking = _number(layer.get("tracking", 0), f"{label}.tracking") * scale
    left, top, right, bottom = layer["_box"]
    lines = _wrap(text, font, tracking, right - left, label) if text else []
    advance = font_size * line_height
    if lines and (len(lines) - 1) * advance + font_size > bottom - top + 1e-6:
        raise RenderError(f"{label} text overflow: {len(lines)} lines exceed box height")
    ascent, _ = font.getmetrics()
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    positions: list[tuple[float, float, str]] = []
    for index, line in enumerate(lines):
        line_width = _line_width(line, font, tracking)
        x = left + {"left": 0, "center": 0.5, "right": 1}[align] * (right - left - line_width)
        baseline = top + ascent + index * advance
        if tracking == 0:
            parts = [(x, baseline, line)]
        else:
            parts = []
            for char in line:
                parts.append((x, baseline, char))
                x += float(font.getlength(char)) + tracking
        for part_x, part_y, part_text in parts:
            if part_text.strip():
                bounds = draw.textbbox((part_x, part_y), part_text, font=font, anchor="ls")
                if (bounds[0] < left - 1e-6 or bounds[1] < top - 1e-6
                        or bounds[2] > right + 1e-6 or bounds[3] > bottom + 1e-6):
                    raise RenderError(f"{label} text overflow: rendered glyphs exceed the text box")
            positions.append((part_x, part_y, part_text))
    return {"_positions": positions, "_font": font,
            "_color": _color(layer.get("color", "#8a3033"), f"{label}.color")}


def load_spec(path: str | Path) -> dict[str, Any]:
    """Read a JSON spec. Pass its parent directory to render_spec/validate_spec."""
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            return _object(json.load(handle), "spec")
    except (OSError, json.JSONDecodeError) as error:
        raise RenderError(f"Cannot read specification {path}: {error}") from error


def _prepare(spec: dict[str, Any], base_dir: str | Path, scale: float) -> dict[str, Any]:
    spec = _object(spec, "spec")
    if _integer(spec.get("version"), "version") != 1:
        raise RenderError("Unsupported specification version; expected 1")
    scale = _number(scale, "scale", minimum=0.01)
    canvas = _object(spec.get("canvas"), "canvas")
    width = _integer(canvas.get("width"), "canvas.width", minimum=1)
    height = _integer(canvas.get("height"), "canvas.height", minimum=1)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    background = _color(canvas.get("color", "#f5f0e8"), "canvas.color")
    grain = _number(canvas.get("grain", 0), "canvas.grain", minimum=0, maximum=1)
    seed = _integer(canvas.get("seed", 0), "canvas.seed")
    base_dir = Path(base_dir).resolve()
    font_references = {alias: _font_reference(value, base_dir, f"fonts.{alias}")
                       for alias, value in _object(spec.get("fonts", {}), "fonts").items()}
    fonts: dict[tuple[str | None, int], ImageFont.FreeTypeFont] = {}
    # Validate even unused font aliases, so a broken package fails before export.
    for alias, (path, index) in font_references.items():
        _load_font(path, index, 12, f"fonts.{alias}")
    raw_layers = spec.get("layers")
    if not isinstance(raw_layers, list):
        raise RenderError("layers must be an ordered array")
    layers = []
    seen = set()
    for index, raw_layer in enumerate(raw_layers):
        layer = dict(_object(raw_layer, f"layers[{index}]"))
        layer_id = layer.get("id")
        if not isinstance(layer_id, str) or not layer_id.strip() or layer_id in seen:
            raise RenderError(f"layers[{index}].id must be a unique nonempty string")
        seen.add(layer_id)
        label = f"layer {layer_id!r}"
        layer["_box"] = _box(layer.get("box"), size, f"{label}.box")
        kind = layer.get("type")
        if kind == "rect":
            layer["_fill"] = _color(layer.get("fill", "#ffffff"), f"{label}.fill")
            stroke = layer.get("stroke")
            layer["_stroke"] = None if stroke is None else _color(stroke, f"{label}.stroke")
            layer["_stroke_width"] = round(_number(layer.get("stroke_width", 1),
                                                    f"{label}.stroke_width", minimum=0) * scale)
            layer["_radius"] = _number(layer.get("radius", 0), f"{label}.radius", minimum=0) * scale
            shadow = layer.get("shadow")
            if shadow is not None:
                shadow = _object(shadow, f"{label}.shadow")
                dx, dy = _pair(shadow.get("offset", [0, 3]), f"{label}.shadow.offset")
                layer["_shadow"] = {
                    "blur": _number(shadow.get("blur", 6), f"{label}.shadow.blur", minimum=0) * scale,
                    "offset": (round(dx * scale), round(dy * scale)),
                    "color": _color(shadow.get("color", "#000000"), f"{label}.shadow.color"),
                    "opacity": _number(shadow.get("opacity", 0.15), f"{label}.shadow.opacity", minimum=0, maximum=1),
                }
        elif kind == "photo":
            path = _path(layer.get("path"), base_dir, f"{label}.path")
            try:
                with Image.open(path) as image:
                    image.verify()
            except (OSError, ValueError) as error:
                raise RenderError(f"{label} cannot read photo {path}: {error}") from error
            layer["_path"] = path
            fit = layer.get("fit", "cover")
            if fit not in ("cover", "contain"):
                raise RenderError(f"{label}.fit must be cover or contain")
            layer["fit"] = fit
            layer["_focus"] = _pair(layer.get("focus", [0.5, 0.5]), f"{label}.focus", normalized=True)
            photo_filter = _object(layer.get("filter", {}), f"{label}.filter")
            preset = photo_filter.get("preset", "none")
            if preset not in ("none", "instant"):
                raise RenderError(f"{label}.filter.preset must be none or instant")
            layer["_filter"] = {
                "preset": preset,
                "strength": _number(photo_filter.get("strength", 1), f"{label}.filter.strength", minimum=0, maximum=1),
                "seed": _integer(photo_filter.get("seed", _derived_seed(seed, layer_id)), f"{label}.filter.seed"),
            }
        elif kind == "text":
            text = layer.get("text")
            if not isinstance(text, str):
                raise RenderError(f"{label}.text must be a string")
            alias = layer.get("font")
            if alias is not None and (not isinstance(alias, str) or alias not in font_references):
                raise RenderError(f"{label}.font must name an alias in fonts; got {alias!r}")
            if alias is None and not text.isascii():
                raise RenderError(f"{label} non-ASCII text requires an explicit font alias in fonts")
            font_size = max(1, round(_number(layer.get("font_size", 24), f"{label}.font_size", minimum=0.01) * scale))
            key = (alias, font_size)
            if key not in fonts:
                try:
                    fonts[key] = (_load_font(*font_references[alias], font_size, f"{label}.font ({alias})")
                                  if alias is not None else ImageFont.load_default(size=font_size))
                except OSError as error:
                    raise RenderError(f"{label} cannot load font: {error}") from error
            font = fonts[key]
            if alias is not None:
                _check_glyphs(text, font, label)
            layer.update(_text_geometry(layer, font, font_size, scale, label))
        else:
            raise RenderError(f"{label}.type must be rect, photo, or text; got {kind!r}")
        layers.append(layer)
    return {"size": size, "background": background, "grain": grain,
            "seed": seed, "layers": layers, "font_references": font_references}


def validate_spec(spec: dict[str, Any], *, base_dir: str | Path = ".",
                  scale: float = 1) -> None:
    """Preflight paths, bounds, font glyphs, text layout, and supported values."""
    _prepare(spec, base_dir, scale)


def _render_rect(canvas: Image.Image, layer: dict[str, Any]) -> None:
    left, top, right, bottom = layer["_box"]
    width, height = right - left, bottom - top
    radius = min(layer["_radius"], width / 2, height / 2)
    shadow = layer.get("_shadow")
    if shadow is not None:
        dx, dy = shadow["offset"]
        # Padding lets a shape at the canvas boundary retain a natural blur.
        padding = math.ceil(shadow["blur"] * 3) + max(abs(dx), abs(dy)) + 1
        mask = Image.new("L", (canvas.width + padding * 2, canvas.height + padding * 2))
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((left + dx + padding, top + dy + padding,
                                right + dx + padding - 1, bottom + dy + padding - 1),
                               radius=radius, fill=round(shadow["opacity"] * shadow["color"][3]))
        mask = mask.filter(ImageFilter.GaussianBlur(shadow["blur"]))
        mask = mask.crop((padding, padding, padding + canvas.width, padding + canvas.height))
        shadow_image = Image.new("RGBA", canvas.size, shadow["color"])
        shadow_image.putalpha(mask)
        canvas.alpha_composite(shadow_image)
    tile = Image.new("RGBA", (width, height))
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, width - 1, height - 1), radius=radius,
                                          fill=layer["_fill"], outline=layer["_stroke"],
                                          width=layer["_stroke_width"])
    canvas.alpha_composite(tile, (left, top))


def _render_photo(canvas: Image.Image, layer: dict[str, Any]) -> None:
    left, top, right, bottom = layer["_box"]
    width, height = right - left, bottom - top
    try:
        with Image.open(layer["_path"]) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except (OSError, ValueError) as error:
        raise RenderError(f"layer {layer['id']!r} cannot decode photo {layer['_path']}: {error}") from error
    if layer["fit"] == "cover":
        factor = max(width / image.width, height / image.height)
        # Float roundoff may make width / factor exceed the source width by
        # 1e-13. Clamp both dimensions and offsets before calling Pillow.
        crop_w = min(float(image.width), width / factor)
        crop_h = min(float(image.height), height / factor)
        focus_x, focus_y = layer["_focus"]
        crop_left = min(max(image.width * focus_x - crop_w / 2, 0), image.width - crop_w)
        crop_top = min(max(image.height * focus_y - crop_h / 2, 0), image.height - crop_h)
        image = image.resize((width, height), Image.Resampling.LANCZOS,
                             box=(crop_left, crop_top,
                                  min(image.width, crop_left + crop_w),
                                  min(image.height, crop_top + crop_h)))
    else:
        image = ImageOps.contain(image, (width, height), Image.Resampling.LANCZOS)
    photo_filter = layer["_filter"]
    if photo_filter["preset"] == "instant":
        image = _instant(image, photo_filter["strength"], photo_filter["seed"])
    canvas.alpha_composite(image, (left + (width - image.width) // 2,
                                   top + (height - image.height) // 2))


def _render_plan(plan: dict[str, Any]) -> Image.Image:
    canvas = Image.new("RGBA", plan["size"], plan["background"])
    canvas = _grain(canvas, round(plan["grain"] * 127), plan["seed"])
    for layer in plan["layers"]:
        if layer["type"] == "rect":
            _render_rect(canvas, layer)
        elif layer["type"] == "photo":
            _render_photo(canvas, layer)
        else:
            # A local tile guarantees all text pixels stay within their layer.
            left, top, right, bottom = layer["_box"]
            tile = Image.new("RGBA", (right - left, bottom - top))
            draw = ImageDraw.Draw(tile)
            for x, baseline, text in layer["_positions"]:
                draw.text((x - left, baseline - top), text, font=layer["_font"],
                          fill=layer["_color"], anchor="ls")
            canvas.alpha_composite(tile, (left, top))
    return canvas


def render_spec(spec: dict[str, Any], *, base_dir: str | Path = ".",
                scale: float = 1) -> Image.Image:
    """Return an RGBA image without writing or altering any source asset."""
    return _render_plan(_prepare(spec, base_dir, scale))


def _protected_paths(spec: dict[str, Any], spec_path: Path) -> set[Path]:
    paths = {spec_path.resolve()}
    for alias, value in spec.get("fonts", {}).items():
        path, _ = _font_reference(value, spec_path.parent, f"fonts.{alias}")
        paths.add(path)
    for layer in spec.get("layers", []):
        if layer.get("type") == "photo":
            paths.add(_path(layer.get("path"), spec_path.parent, "photo"))
    return paths


def _save(image: Image.Image, output: Path, protected: set[Path]) -> None:
    output = output.resolve()
    if output in protected:
        raise RenderError(f"Output would overwrite a source asset or specification: {output}")
    if output.suffix.lower() != ".png":
        raise RenderError(f"Output must have a .png extension: {output}")
    temporary = None
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix=f".{output.stem}-", suffix=".png",
                                         dir=output.parent, delete=False) as handle:
            temporary = Path(handle.name)
        image.save(temporary, format="PNG")
        os.replace(temporary, output)
    except OSError as error:
        raise RenderError(f"Cannot write output {output}: {error}") from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--spec", type=Path, help="version-1 JSON specification")
    inputs.add_argument("--batch", type=Path, help="JSON array of spec paths, relative to the batch file")
    parser.add_argument("--output", type=Path, help="output PNG for --spec")
    parser.add_argument("--output-dir", type=Path, help="output directory for --batch")
    parser.add_argument("--scale", type=float, default=1, help="output resolution multiplier (default: 1)")
    parser.add_argument("--validate-only", action="store_true", help="validate without creating output files")
    args = parser.parse_args(argv)
    try:
        if args.spec is not None:
            if args.output_dir is not None:
                raise RenderError("Use --output with --spec, not --output-dir")
            if not args.validate_only and args.output is None:
                raise RenderError("--output is required unless --validate-only is used")
            spec_path = args.spec.resolve()
            spec = load_spec(spec_path)
            plan = _prepare(spec, spec_path.parent, args.scale)
            if args.validate_only:
                print(f"Valid: {spec_path}")
            else:
                _save(_render_plan(plan), args.output, _protected_paths(spec, spec_path))
                print(f"Rendered: {args.output.resolve()}")
        else:
            if args.output is not None:
                raise RenderError("Use --output-dir with --batch, not --output")
            if not args.validate_only and args.output_dir is None:
                raise RenderError("--output-dir is required for batch rendering")
            try:
                entries = json.loads(args.batch.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise RenderError(f"Cannot read batch manifest {args.batch}: {error}") from error
            if not isinstance(entries, list) or not entries:
                raise RenderError("Batch manifest must be a nonempty JSON array of specification paths")
            jobs = []
            names = set()
            protected = {args.batch.resolve()}
            # Preflight the entire manifest before rendering its first image.
            for entry in entries:
                path = _path(entry, args.batch.resolve().parent, "batch entry")
                spec = load_spec(path)
                validate_spec(spec, base_dir=path.parent, scale=args.scale)
                name = f"{path.stem}.png"
                if name.casefold() in names:
                    raise RenderError(f"Batch contains duplicate output name: {name}")
                names.add(name.casefold())
                protected.update(_protected_paths(spec, path))
                jobs.append((path, spec, name))
            if not args.validate_only:
                for _, _, name in jobs:
                    if (args.output_dir / name).resolve() in protected:
                        raise RenderError(f"Batch output would overwrite a source asset: {name}")
            for path, spec, name in jobs:
                if args.validate_only:
                    print(f"Valid: {path}")
                else:
                    output = args.output_dir / name
                    _save(render_spec(spec, base_dir=path.parent, scale=args.scale), output, protected)
                    print(f"Rendered: {output.resolve()}")
    except (RenderError, Image.DecompressionBombError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
