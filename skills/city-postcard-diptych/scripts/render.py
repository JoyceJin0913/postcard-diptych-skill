"""Compose supplied city postcard layers. Paths are relative to the layout."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps

CARD = (1776, 1200)
PANEL = (888, 1200)
TILES = {
    "left": (78, 178, 494, 844),
    "upper": (608, 178, 584, 456),
    "lower": (608, 670, 584, 352),
}
# Midpoint of each gutter in the lower card, measured from its upper left.
JUNCTION = (590, 652)
DPI = (304.8, 304.8)


def load(path, mode="RGB"):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert(mode)


def signature(im):
    return im.size, im.resize((64, 64), Image.Resampling.LANCZOS).tobytes()


def swatches(root, photos):
    """Allocate identical sample area to each distinct photograph."""
    seen = set()
    samples = []
    for path in photos.values():
        photo = load(root / path)
        key = signature(photo)
        if key not in seen:
            samples.append(photo.resize((80, 80)))
            seen.add(key)
    if not samples:
        raise ValueError("No source photos")
    strip = Image.new("RGB", (80, 80 * len(samples)))
    for i, sample in enumerate(samples):
        strip.paste(sample, (0, 80 * i))
    indexed = strip.quantize(colors=12)
    palette = indexed.getpalette()
    return [
        ("#%02X%02X%02X" % tuple(palette[i*3:i*3+3]), round(100 * n / (80 * strip.height), 1))
        for n, i in sorted(indexed.getcolors(), reverse=True)
    ]


def check_sources(root, spec):
    paths = spec["photos"]
    used = {}
    roles = ["hero", "backdrop", *TILES, "cutout"]
    if "source" in spec["panel"]:
        roles.append("panel")
    for role in roles:
        key = spec[role]["source"]
        if key not in paths:
            raise ValueError(f"Unknown photo ID {key} in {role}")
        mark = signature(load(root / paths[key]))
        if mark in used:
            raise ValueError(f"Repeated photo in {used[mark]} and {role}")
        used[mark] = role
    panel_mark = signature(load(root / spec["panel"]["file"]))
    if panel_mark in used:
        raise ValueError(f"Panel reuses photo from {used[panel_mark]}")


def photo_tile(root, spec, role, size):
    item = spec[role]
    photo = load(root / spec["photos"][item["source"]])
    x, y, r, b = item.get("crop", [0, 0, 1, 1])
    if not (0 <= x < r <= 1 and 0 <= y < b <= 1):
        raise ValueError(f"Invalid crop for {role}")
    w, h = photo.size
    photo = photo.crop((round(x*w), round(y*h), round(r*w), round(b*h)))
    fx, fy = item.get("focus", [0.5, 0.5])
    if not (0 <= fx <= 1 and 0 <= fy <= 1):
        raise ValueError(f"Invalid focus for {role}")
    w, h = photo.size
    scale = min(w/size[0], h/size[1])
    cw, ch = size[0]*scale, size[1]*scale
    left = min(max(fx*w - cw/2, 0), w-cw)
    top = min(max(fy*h - ch/2, 0), h-ch)
    return photo.resize(size, Image.Resampling.LANCZOS,
                        box=(left, top, min(w, left+cw), min(h, top+ch)))


def place_cutout(root, item):
    cut = load(root / item["file"], "RGBA")
    alpha = cut.getchannel("A")
    bounds = alpha.point(lambda a: 255 if a >= 64 else 0).getbbox()
    if not bounds or alpha.getextrema()[0] > 10:
        raise ValueError("Provide an isolated cutout with transparent background")
    cut = cut.crop(bounds)
    width = item.get("width", 0.21)
    dx, dy = item.get("offset", [0, 0])
    if not 0.1 <= width <= 0.35 or max(abs(dx), abs(dy)) > 70:
        raise ValueError("Keep cutout close to the junction and within width limits")
    scale = min(CARD[0] * width / cut.width, 440 / cut.height)
    cut = cut.resize((max(1, round(cut.width*scale)), max(1, round(cut.height*scale))),
                     Image.Resampling.LANCZOS)
    x, y = JUNCTION
    pos = (round(x+dx-cut.width/2), round(y+dy-cut.height/2))
    layer = Image.new("RGBA", CARD)
    layer.alpha_composite(cut, pos)
    solid = layer.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    total = solid.histogram()[255]
    if total < 500 or solid.crop((x-30, y-30, x+30, y+30)).histogram()[255] < 100:
        raise ValueError("Cutout misses the junction")
    for role, (xx, yy, w, h) in TILES.items():
        overlap = solid.crop((xx, yy, xx+w, yy+h)).histogram()[255]
        if overlap < 0.05 * total:
            raise ValueError(f"Cutout needs more visible overlap with {role}")
    return layer


def typeset(root, spec):
    layer = Image.new("RGBA", PANEL)
    draw = ImageDraw.Draw(layer)
    for key, x, y, width, size, gap in [
        ("title", 480, 64, 338, 46, 58),
        ("caption", 68, 1024, 760, 38, 54),
    ]:
        if key not in spec:
            continue
        entry = spec[key]
        lines = entry["lines"]
        if isinstance(lines, str) or not 1 <= len(lines) <= 2:
            raise ValueError(f"{key} requires one or two lines")
        font = ImageFont.truetype(str(root / entry["font"]), size)
        box_width = max(draw.textlength(line, font=font) for line in lines)
        if box_width > width:
            raise ValueError(f"Shorten {key} or prepare a separate typography layer")
        if key == "title":
            x += round(width-box_width)
        for i, line in enumerate(lines):
            draw.text((x, y+i*gap), line, font=font, anchor="lt", fill=spec["palette"]["ink"])
    return layer


def compose(root, spec):
    check_sources(root, spec)
    colors = spec["palette"]
    for key in ("frame", "paper", "accent", "ink"):
        ImageColor.getrgb(colors[key])
    radius = spec["backdrop"].get("blur", 6)
    if not 2 <= radius <= 60:
        raise ValueError("Background blur radius must be 2–60 pixels")
    top = Image.new("RGB", CARD, colors["paper"])
    top.paste(photo_tile(root, spec, "hero", PANEL), (0, 0))
    panel = load(root / spec["panel"]["file"], "RGBA")
    panel = ImageOps.contain(panel, PANEL, Image.Resampling.LANCZOS)
    top.paste(panel, (888+(888-panel.width)//2, (1200-panel.height)//2), panel)
    text = typeset(root, spec)
    top.paste(text, (888, 0), text)

    base = photo_tile(root, spec, "backdrop", CARD).filter(ImageFilter.GaussianBlur(radius))
    inserts = Image.new("RGBA", CARD)
    for role, (x, y, w, h) in TILES.items():
        inserts.paste(photo_tile(root, spec, role, (w, h)), (x, y))
    cutout = place_cutout(root, spec["cutout"])
    bottom = base.copy()
    bottom.paste(inserts, (0, 0), inserts)
    bottom.paste(cutout, (0, 0), cutout)
    pair = Image.new("RGB", (2172, 2896), colors["frame"])
    pair.paste(top, (198, 174))
    pair.paste(bottom, (198, 1522))
    return {"pair": pair, "top": top, "bottom": bottom, "backdrop": base,
            "inserts": inserts, "cutout": cutout, "text": text}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--swatches", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        spec = json.loads(args.layout.read_text(encoding="utf-8"))
        root = args.layout.parent
        if args.swatches:
            print(json.dumps(swatches(root, spec["photos"])))
            return
        layers = compose(root, spec)
        if args.check:
            print("Layout OK")
            return
        args.output.mkdir(parents=True, exist_ok=False)
        for name, img in layers.items():
            img.save(args.output / f"{name}.png", dpi=DPI)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
