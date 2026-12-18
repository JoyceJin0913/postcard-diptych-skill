"""Lay out the photo poetry diptych from a local, editable JSON plan."""
import argparse
import colorsys
import json
import math
import unicodedata
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps

CANVAS = (2520, 3360)
CARD = (2016, 1512)
# All boxes are (left, top, width, height), in card pixels except the backdrop.
SLOTS = {
    "backdrop": (0, 0, *CANVAS),
    "first": (143, 143, 650, 366),
    "second": (143, 995, 650, 366),
    "hero": (965, 0, 1051, 1512),
    "feature": (0, 0, 1570, 1512),
    "portrait": (1316, 165, 544, 779),
    "detail": (1053, 838, 570, 322),
}
TEXT = {
    "poem": ((989, 24, 590, 360), 56, 85, "light"),
    "note": ((143, 660, 650, 177), 35, 39, "ink"),
    "signature": ((143, 1380, 650, 95), 55, 65, "ink"),
    "caption": ((1596, 1179, 386, 290), 55, 62, "accent"),
}


def load(path, mode="RGB"):
    with Image.open(path) as src:
        return ImageOps.exif_transpose(src).convert(mode)


def sample(im):
    return im.resize((48, 48), Image.Resampling.BOX)


def palette(root, photos):
    """Each different source contributes one equal-sized sample, before cropping."""
    seen, buckets = set(), [0.0] * 24
    for path in photos.values():
        thumb = sample(load(root / path))
        if thumb.tobytes() in seen:
            continue
        seen.add(thumb.tobytes())
        for (r, g, b) in thumb.getdata():
            chroma = (max(r, g, b) - min(r, g, b)) / 255
            if chroma < 0.08:
                continue
            hue = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0]
            buckets[round(24 * hue) % 24] += min(0.45, chroma)
    if not seen:
        raise ValueError("No photographs supplied")
    # Vote over neighbouring hues so that small shifts do not split one family.
    scores = [w + 0.55 * (buckets[i - 1] + buckets[(i + 1) % 24])
              for i, w in enumerate(buckets)]
    hue = scores.index(max(scores)) / 24
    strength = min(1.0, max(scores) / (48 * 48 * len(seen) * 0.045))

    def tone(lightness, saturation):
        rgb = colorsys.hls_to_rgb(hue, lightness, saturation * strength)
        return "#%02x%02x%02x" % tuple(round(v * 255) for v in rgb)

    return {"paper": tone(0.973, 0.42), "ink": tone(0.145, 0.16),
            "accent": tone(0.32, 0.68), "light": tone(0.735, 0.88)}


def fit(im, item, size):
    x, y, right, bottom = item.get("crop", [0, 0, 1, 1])
    fx, fy = item.get("focus", [0.5, 0.5])
    if not (0 <= x < right <= 1 and 0 <= y < bottom <= 1 and 0 <= fx <= 1 and 0 <= fy <= 1):
        raise ValueError("Invalid normalized crop or focus")
    w, h = im.size
    left, top, r, b = round(x*w), round(y*h), round(right*w), round(bottom*h)
    if left >= r or top >= b:
        raise ValueError("Crop contains no pixels")
    im = im.crop((left, top, r, b))
    scale = min(im.width / size[0], im.height / size[1])
    cw, ch = size[0] * scale, size[1] * scale
    left = max(0, min(im.width - cw, fx * im.width - cw / 2))
    top = max(0, min(im.height - ch, fy * im.height - ch / 2))
    return im.resize(size, Image.Resampling.LANCZOS,
                     box=(left, top, min(im.width, left+cw), min(im.height, top+ch)))


def place(root, files, role, item, used, colors):
    x, y, w, h = SLOTS[role]
    source = item["source"]
    photo = load(root / files[source])
    key = sample(photo).tobytes()
    if key in used:
        raise ValueError(f"Repeated source in {role} and {used[key]}")
    used[key] = role
    if "plate" in item:
        if role not in ("hero", "feature") or "mask" in item:
            raise ValueError("Use a prepared plate only on hero or feature, without a mask")
        photo = load(root / item["plate"])
        key = sample(photo).tobytes()
        if key in used and used[key] != role:
            raise ValueError(f"Repeated plate in {role} and {used[key]}")
        used[key] = role
    if "mask" in item and role != "feature":
        raise ValueError("Only feature accepts a selective-color mask")
    tile = fit(photo, item, (w, h))
    if role == "hero" or (role == "feature" and "plate" not in item):
        gray = ImageOps.grayscale(tile).convert("RGB")
        if "mask" in item:
            mask = load(root / item["mask"], "L")
            if mask.size != photo.size:
                raise ValueError("Mask must match the upright feature size")
            tile = Image.composite(tile, gray, fit(mask, item, (w, h)))
        else:
            tile = gray
    if role == "backdrop":
        blur = item.get("blur", 16)
        if not 0 < blur <= 120:
            raise ValueError("Set a positive backdrop blur of at most 120 pixels")
        return tile.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", CARD)
    if role in ("portrait", "detail"):
        radius = 14 if role == "portrait" else 6
        matte = Image.new("L", (w, h))
        ImageDraw.Draw(matte).rounded_rectangle((0, 0, w-1, h-1), radius, fill=255)
        layer.paste(tile, (x, y), matte)
        ImageDraw.Draw(layer).rounded_rectangle((x, y, x+w-1, y+h-1), radius,
                                                outline=colors["accent"], width=7)
    else:
        layer.paste(tile, (x, y))
    return layer


def typeset(root, role, text, colors):
    default_box, size, step, ink = TEXT[role]
    x, y, width, height = text.get("box", default_box)
    if not (0 <= x < x+width <= CARD[0] and 0 <= y < y+height <= CARD[1]):
        raise ValueError(f"Invalid text box for {role}")
    lines = text["lines"]
    if (not isinstance(lines, list) or not lines or
            not all(isinstance(t, str) and t.strip() and "\n" not in t for t in lines)):
        raise ValueError(f"{role} needs a list of non-empty lines")
    font = ImageFont.truetype(str(root / text["font"]), text.get("size", size),
                              index=text.get("index", 0))
    # Compare with this face's missing-glyph bitmap, ignoring joiners and marks.
    missing = font.getmask("\U0010ffff")
    for char in sorted(set("".join(lines))):
        if char.isspace() or unicodedata.category(char) in ("Cf", "Mn", "Me"):
            continue
        glyph = font.getmask(char)
        if glyph.size == missing.size and bytes(glyph) == bytes(missing):
            raise ValueError(f"{role} font lacks glyph {char!r} (U+{ord(char):04X})")
    options = {k: text[k] for k in ("language", "direction") if k in text}
    if options and not ImageFont.core.HAVE_RAQM:
        raise ValueError("Use a RAQM-enabled Pillow build for language or direction")
    layer = Image.new("RGBA", CARD)
    draw = ImageDraw.Draw(layer)
    boxes = [draw.textbbox((0, 0), line, font=font, **options) for line in lines]
    # Keep a common baseline grid even when only some lines contain descenders.
    offset = min(box[1] for box in boxes)
    advance = text.get("step", step)
    right = role == "signature" or options.get("direction") == "rtl"
    color = colors[text.get("color", ink)]
    last = 0
    for i, (line, (l, t, r, b)) in enumerate(zip(lines, boxes)):
        row = i * advance - offset
        if r-l > width or row+b > height or row+t < last:
            raise ValueError(f"Text overflow or overlap in {role}, line {i+1}")
        last = row + b
        draw.text((x + (width-r if right else -l), y+row), line, fill=color,
                  font=font, **options)
    if role in ("note", "poem") and text.get("marks", "box" not in text):
        for cy in ([590, 896] if role == "note" else [430]):
            cx = 158 if role == "note" else 1012
            for angle in (0, math.pi/3, -math.pi/3):
                dx, dy = 15 * math.sin(angle), 15 * math.cos(angle)
                draw.line((cx-dx, cy-dy, cx+dx, cy+dy), fill=color, width=4)
    return layer


def stars(colors):
    layer = Image.new("RGBA", CARD)
    draw = ImageDraw.Draw(layer)
    for i, (x, y, r) in enumerate([(1160, 150, 9), (1222, 234, 23), (1062, 315, 33),
                                   (1236, 358, 10), (1148, 461, 15), (1211, 565, 25),
                                   (1072, 612, 12), (1157, 713, 14), (1260, 781, 28)]):
        color = colors["light" if i % 2 else "paper"]
        if i in (0, 3, 7):
            draw.ellipse((x-r, y-r, x+r, y+r), fill=color)
        else:
            points = []
            for j in range(10):
                angle = i * 0.38 + j * math.pi / 5
                radius = r if j % 2 == 0 else r * 0.405
                points.append((x + radius*math.sin(angle), y - radius*math.cos(angle)))
            draw.polygon(points, fill=color)
    return layer


def compose(root, spec):
    files, slots = spec["photos"], spec["slots"]
    colors = {**palette(root, files), **spec.get("palette", {})}
    for value in colors.values():
        if len(ImageColor.getrgb(value)) != 3:
            raise ValueError("Use opaque RGB colors")
    text = spec.get("text", {})
    unknown = (slots.keys() - SLOTS.keys()) | (text.keys() - TEXT.keys())
    if unknown:
        raise ValueError(f"Unknown slots or text: {sorted(unknown)}")
    for required in ("hero", "feature"):
        if required not in slots:
            raise ValueError(f"Missing {required}")
    layers = {}
    used = {}
    for role in SLOTS:
        if role in slots:
            layers[role] = place(root, files, role, slots[role], used, colors)
    if spec.get("stars", "portrait" in slots):
        layers["stars"] = stars(colors)
    for role, entry in text.items():
        layers[role] = typeset(root, role, entry, colors)
    for card, order in (("top", ("first", "second", "hero", "note", "signature", "poem")),
                        ("bottom", ("feature", "stars", "portrait", "detail", "caption"))):
        page = Image.new("RGB", CARD, colors["paper"])
        for key in order:
            if key in layers:
                page.paste(layers[key], (0, 0), layers[key])
        layers[card] = page
    pair = layers["backdrop"].copy() if "backdrop" in layers else Image.new("RGB", CANVAS, colors["ink"])
    pair.paste(layers["top"], (252, 116))
    pair.paste(layers["bottom"], (252, 1688))
    layers["pair"] = pair
    return layers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--palette", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        spec = json.loads(args.layout.read_text(encoding="utf-8"))
        root = args.layout.parent
        if args.palette:
            print(json.dumps(palette(root, spec["photos"]), indent=2))
            return
        layers = compose(root, spec)
        if args.check:
            print("Layout OK")
            return
        dest = args.output
        dest.mkdir(parents=True, exist_ok=False)
        (dest / "layers").mkdir()
        for name, image in layers.items():
            path = dest if name in ("top", "bottom", "pair") else dest / "layers"
            image.save(path / f"{name}.png", dpi=(336, 336))
        layers["pair"].resize((1260, 1680), Image.Resampling.LANCZOS).save(dest / "preview.png")
    except (OSError, TypeError, KeyError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
