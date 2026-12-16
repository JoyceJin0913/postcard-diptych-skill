#!/usr/bin/env python3
"""Restore selected portions of an aligned photograph into a finished ink edit."""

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


def load_rgb(base, filename):
    if not isinstance(filename, str) or not filename:
        raise ValueError("photo and art must both specify file paths")
    with Image.open(base / filename) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def make_mask(size, regions):
    if not isinstance(regions, list) or not regions:
        raise ValueError("regions must be a nonempty list")
    w, h = size
    mask = Image.new("L", size)
    for index, region in enumerate(regions):
        fields(region, {"points", "feather"}, f"region {index}")
        points = region.get("points")
        if not isinstance(points, list) or len(points) < 3:
            raise ValueError(f"region {index} needs at least three points")
        pixels = []
        for point in points:
            x, y = pair(point, "point")
            if not (0 <= x <= 1 and 0 <= y <= 1):
                raise ValueError("point coordinates must be in [0, 1]")
            pixels.append((round(x * (w - 1)), round(y * (h - 1))))
        area = sum(x * v - y * u for (x, y), (u, v) in zip(pixels, pixels[1:] + pixels[:1]))
        if area == 0:
            raise ValueError(f"region {index} has zero area at this resolution")
        feather = number(region.get("feather", 0.02), "feather")
        if not 0 <= feather <= 1:
            raise ValueError("feather must be in [0, 1]")
        core = Image.new("L", size)
        ImageDraw.Draw(core).polygon(pixels, fill=255)
        if feather:
            # A blurred step has half strength on its edge. Keep the core solid,
            # including tips that a Gaussian would otherwise wash away.
            fringe = core.filter(ImageFilter.GaussianBlur(feather * min(size)))
            core = ImageChops.lighter(core, fringe.point(lambda value: min(255, 2 * value)))
        mask = ImageChops.lighter(mask, core)
    return mask


def position(photo, mask, align):
    fields(align, {"scale", "offset"}, "align")
    scale = number(align.get("scale", 1), "scale")
    dx, dy = pair(align.get("offset", [0, 0]), "offset")
    if scale <= 0:
        raise ValueError("scale must be positive")
    if (scale, dx, dy) == (1, 0, 0):
        return photo
    w, h = photo.size
    left = w * (0.5 + dx - scale / 2)
    top = h * (0.5 + dy - scale / 2)
    x0, y0, x1, y1 = mask.getbbox()
    if x0 < left or y0 < top or x1 > left + w * scale or y1 > top + h * scale:
        raise ValueError("photo must cover every region and feather after alignment")
    # Pillow's transform maps output coordinates back into the source.
    inverse = (1 / scale, 0, -left / scale, 0, 1 / scale, -top / scale)
    return photo.transform(photo.size, Image.Transform.AFFINE, inverse, Image.Resampling.BICUBIC)


def blend(path, long_edge):
    spec = json.loads(path.read_text(encoding="utf-8"))
    fields(spec, {"photo", "art", "regions", "align"}, "spec")
    photo = load_rgb(path.parent, spec.get("photo"))
    art = load_rgb(path.parent, spec.get("art"))
    if abs((art.width * photo.height) / (art.height * photo.width) - 1) > 0.005:
        raise ValueError("match the artwork to the oriented photo aspect ratio before blending")
    size = photo.size
    if long_edge is not None:
        if long_edge < 1:
            raise ValueError("long edge must be positive")
        size = tuple(max(1, round(side * long_edge / max(size))) for side in size)
    mask = make_mask(size, spec.get("regions"))
    if photo.size != size:
        photo = photo.resize(size, Image.Resampling.LANCZOS)
    photo = position(photo, mask, spec.get("align", {}))
    art = art.resize(size, Image.Resampling.LANCZOS)
    return Image.composite(photo, art, mask), mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path, help="Local JSON blend plan")
    parser.add_argument("--output", required=True, type=Path, help="New result PNG")
    parser.add_argument("--mask", type=Path, help="Optional new grayscale PNG, white = photo")
    parser.add_argument("--long-edge", type=int, help="Output pixels, defaults to photo size")
    args = parser.parse_args()
    try:
        targets = [args.output] + ([args.mask] if args.mask else [])
        if len({p.resolve() for p in targets}) != len(targets):
            raise ValueError("choose separate output and mask paths")
        for target in targets:
            if target.exists() or target.is_symlink() or target.suffix.lower() != ".png":
                raise ValueError(f"choose a new .png path for {target}")
        result, mask = blend(args.spec, args.long_edge)
        for target, image in zip(targets, (result, mask)):
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                image.save(stream, "PNG")
        print(f"{args.output} ({result.width} x {result.height})")
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
