#!/usr/bin/env python3
"""Export a photo-weight map or blend an aligned photograph with an ink edit."""

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def number(value, name):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def pair(value, name):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} must be an [x, y] pair")
    return number(value[0], name), number(value[1], name)


def fields(obj, allowed, name):
    if not isinstance(obj, dict) or obj.keys() - allowed:
        raise ValueError(f"{name} expects an object with keys from {sorted(allowed)}")


def load_rgb(base, filename, name):
    if not isinstance(filename, str) or not filename:
        raise ValueError(f"{name} must specify a file path")
    with Image.open(base / filename) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def load_map(path, size):
    with Image.open(path) as im:
        if (im.format != "PNG" or im.mode != "L" or "transparency" in im.info
                or im.is_animated):
            raise ValueError("map must be a single grayscale PNG without transparency. "
                             "Export in 8-bit grayscale mode.")
        if im.size != size:
            raise ValueError(f"map must match the {size[0]} x {size[1]} canvas. "
                             "Use the same --long-edge in both steps.")
        return im.copy()


def canvas_point(point, size):
    x, y = pair(point, "point")
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError("point coordinates must be in [0, 1]")
    return x * (size[0] - 1), y * (size[1] - 1)


def directional_fade(size, fade):
    """Project each pixel onto the start-to-end vector in canvas pixels."""
    if not isinstance(fade, list) or len(fade) != 2:
        raise ValueError("fade must contain a start point and an end point")
    x0, y0 = canvas_point(fade[0], size)
    x1, y1 = canvas_point(fade[1], size)
    length = math.hypot(x1 - x0, y1 - y0)
    if length < 1:
        raise ValueError("fade points must be at least one pixel apart")
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    # Interpolate between signed distances -span and +span. Keep float values
    # until conversion to L so a short diagonal still ends at exactly zero.
    span = math.hypot(*size)
    ramp = Image.new("F", (1, 2))
    ramp.putdata([255.5 + 255 * span / length, 255.5 - 255 * span / length])
    # The two samples have centers at y=0.5 and y=1.5 in Pillow coordinates.
    a, b = ux / (2 * span), uy / (2 * span)
    offset = 1 - a * (x0 + 0.5) - b * (y0 + 0.5)
    return ramp.transform(size, Image.Transform.AFFINE, (0, 0, 0.5, a, b, offset),
                          Image.Resampling.BILINEAR).convert("L")


def make_mask(size, regions):
    if not isinstance(regions, list) or not regions:
        raise ValueError("regions must be a nonempty list")
    mask = Image.new("L", size)
    for index, region in enumerate(regions):
        fields(region, {"points", "feather", "weight", "fade"}, f"region {index}")
        points = region.get("points")
        if not isinstance(points, list) or len(points) < 3:
            raise ValueError(f"region {index} needs at least three points")
        pixels = [tuple(map(round, canvas_point(point, size))) for point in points]
        area = sum(x * v - y * u for (x, y), (u, v) in zip(pixels, pixels[1:] + pixels[:1]))
        if area == 0:
            raise ValueError(f"region {index} has zero area at this resolution")
        feather = number(region.get("feather", 0.02), "feather")
        if not 0 <= feather <= 1:
            raise ValueError("feather must be in [0, 1]")
        weight = number(region.get("weight", 1), "weight")
        if not 0 < weight <= 1:
            raise ValueError("weight must be in (0, 1]")
        core = Image.new("L", size)
        ImageDraw.Draw(core).polygon(pixels, fill=255)
        if feather:
            # A blurred step has half strength on its edge. Keep the core solid,
            # including tips that a Gaussian would otherwise wash away.
            fringe = core.filter(ImageFilter.GaussianBlur(feather * min(size)))
            core = ImageChops.lighter(core, fringe.point(lambda value: min(255, 2 * value)))
        if weight < 1:
            core = core.point(lambda value: round(value * weight))
        if "fade" in region:
            core = ImageChops.multiply(core, directional_fade(size, region["fade"]))
        mask = ImageChops.lighter(mask, core)
    return mask


def alignment_transform(mask, align):
    fields(align, {"scale", "offset"}, "align")
    scale = number(align.get("scale", 1), "scale")
    dx, dy = pair(align.get("offset", [0, 0]), "offset")
    if scale <= 0:
        raise ValueError("scale must be positive")
    if (scale, dx, dy) == (1, 0, 0):
        return None
    bounds = mask.getbbox()
    if bounds is None:
        return None
    w, h = mask.size
    left = w * (0.5 + dx - scale / 2)
    top = h * (0.5 + dy - scale / 2)
    x0, y0, x1, y1 = bounds
    if x0 < left or y0 < top or x1 > left + w * scale or y1 > top + h * scale:
        raise ValueError("photo must cover every region and feather after alignment")
    # Pillow's transform maps output coordinates back into the source.
    return (1 / scale, 0, -left / scale, 0, 1 / scale, -top / scale)


def blend(path, long_edge, *, map_input=None, map_only=None):
    spec = json.loads(path.read_text(encoding="utf-8"))
    fields(spec, {"photo", "art", "regions", "align"}, "spec")
    if map_only and isinstance(spec.get("art"), str):
        if map_only.resolve() == (path.parent / spec["art"]).resolve():
            raise ValueError("choose separate paths for the map and the planned artwork")
    photo = load_rgb(path.parent, spec.get("photo"), "photo")
    size = photo.size
    if long_edge is not None:
        if long_edge < 1:
            raise ValueError("long edge must be positive")
        size = tuple(max(1, round(side * long_edge / max(size))) for side in size)
    # A saved map may have been hand-painted. Never reconstruct or blur it.
    mask = load_map(map_input, size) if map_input else make_mask(size, spec.get("regions"))
    inverse = alignment_transform(mask, spec.get("align", {}))
    if map_only:
        return None, mask

    art = load_rgb(path.parent, spec.get("art"), "art")
    if abs((art.width * photo.height) / (art.height * photo.width) - 1) > 0.005:
        raise ValueError("match the artwork to the oriented photo aspect ratio before blending")
    if photo.size != size:
        photo = photo.resize(size, Image.Resampling.LANCZOS)
    if inverse is not None:
        photo = photo.transform(size, Image.Transform.AFFINE, inverse, Image.Resampling.BICUBIC)
    art = art.resize(size, Image.Resampling.LANCZOS)
    return Image.composite(photo, art, mask), mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path, help="Local JSON blend plan")
    target_group = parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument("--map-only", type=Path, help="Save a grayscale PNG before making art")
    target_group.add_argument("--output", type=Path, help="New result PNG")
    parser.add_argument("--map-input", type=Path, help="Use this saved PNG instead of spec regions")
    parser.add_argument("--mask", type=Path, help="Also export the map used for --output")
    parser.add_argument("--long-edge", type=int, help="Output pixels, defaults to photo size")
    args = parser.parse_args()
    if args.map_only and (args.map_input or args.mask):
        parser.error("--map-input and --mask require --output")
    try:
        targets = [args.map_only or args.output] + ([args.mask] if args.mask else [])
        if len({p.resolve() for p in targets}) != len(targets):
            raise ValueError("choose separate output and mask paths")
        for target in targets:
            if target.exists() or target.is_symlink() or target.suffix.lower() != ".png":
                raise ValueError(f"choose a new .png path for {target}")
        result, mask = blend(args.spec, args.long_edge, map_input=args.map_input,
                             map_only=args.map_only)
        images = (mask,) if args.map_only else (result, mask)
        for target, image in zip(targets, images):
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                image.save(stream, "PNG")
            print(f"{target} ({image.width} x {image.height})")
        if args.map_only or args.map_input:
            counts = mask.histogram()
            total = mask.width * mask.height
            print(f"White (photo) {counts[255] / total:.1%}, "
                  f"gray (blend) {sum(counts[1:255]) / total:.1%}, "
                  f"black (ink) {counts[0] / total:.1%}")
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
