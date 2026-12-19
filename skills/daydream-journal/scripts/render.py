"""Lay out a Daydream Journal from local photographs, text and optional artwork."""
import argparse
import colorsys
import json
import math
import unicodedata
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps

CANVAS, CARD = (2430, 3240), (2142, 1206)
TOP, BOTTOM = (144, 405), (144, 1704)
PHOTOS = {"hero": (0, 0, *CARD), "scene": (0, 0, 1008, 1206),
          "detail": (1188, 420, 954, 537), "backdrop": (0, 0, *CANVAS)}
TEXT = {"title": (220, 29, 1500, 455), "arc": (39, 734, 930, 300),
        "poem": (1032, 14, 1092, 345), "caption": (1032, 1034, 1092, 159)}
BUBBLE = (234, 87, 936, 482)
PAPER = Path(__file__).resolve().parents[1] / "assets/paper.jpg"


def load(path, mode="RGB"):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert(mode)


def sample(im):
    return im.resize((48, 48), Image.Resampling.BOX).tobytes()


def palette(root, photos):
    """Give each distinct full frame the same area, regardless of assignment or size."""
    seen = {sample(load(root / path)) for path in photos.values()}
    if not seen:
        raise ValueError("Supply at least one photograph")
    bins = [0.0] * 36
    light = 0
    for data in sorted(seen):
        for r, g, b in zip(data[::3], data[1::3], data[2::3]):
            light += (r*3 + g*6 + b) / 2550
            spread = max(r, g, b) - min(r, g, b)
            if spread < 12:
                continue
            hue = colorsys.rgb_to_hsv(r, g, b)[0]
            bins[round(hue*36) % 36] += min(1, (spread - 11) / 72)
    count = 48 * 48 * len(seen)
    # Adjacent hues vote together, including reds either side of zero.
    votes = [v + 0.65*(bins[i-1] + bins[(i+1) % 36]) for i, v in enumerate(bins)]
    hue = votes.index(max(votes)) / 36
    strength = min(1, max(votes) / (0.14 * count))
    exposure = light / count - 0.5

    def tone(level, saturation):
        rgb = colorsys.hls_to_rgb(hue, level, saturation * strength)
        return "#%02x%02x%02x" % tuple(round(c*255) for c in rgb)

    return {"ground": tone(0.64 + 0.28*exposure, 0.39),
            "paper": tone(0.973 + 0.02*exposure, 0.56),
            "ink": tone(0.275 + 0.12*exposure, 0.36),
            "accent": tone(0.35 + 0.10*exposure, 0.48),
            "light": tone(0.965, 0.69)}


def colors_for(root, spec):
    colors = palette(root, spec["photos"])
    for key, value in spec.get("palette", {}).items():
        if key not in colors or len(ImageColor.getrgb(value)) != 3:
            raise ValueError(f"Unknown palette key or non-RGB value: {key}")
        colors[key] = value
    return colors


def fit(photo, item, size):
    x, y, r, b = item.get("crop", [0, 0, 1, 1])
    fx, fy = item.get("focus", [0.5, 0.5])
    if not (0 <= x < r <= 1 and 0 <= y < b <= 1 and 0 <= fx <= 1 and 0 <= fy <= 1):
        raise ValueError("Use normalized crop and focus coordinates")
    w, h = photo.size
    area = (round(x*w), round(y*h), round(r*w), round(b*h))
    if area[2] <= area[0] or area[3] <= area[1]:
        raise ValueError("Empty photo crop")
    im = photo.crop(area)
    scale = min(im.width / size[0], im.height / size[1])
    w, h = size[0]*scale, size[1]*scale
    left = max(0, min(im.width-w, fx*im.width-w/2))
    top = max(0, min(im.height-h, fy*im.height-h/2))
    return im.resize(size, Image.Resampling.LANCZOS,
                     box=(left, top, min(im.width, left+w), min(im.height, top+h)))


def box_for(item, default, bounds):
    x, y, w, h = item.get("box", default)
    if not (all(type(i) is int for i in (x, y, w, h)) and
            0 <= x < x+w <= bounds[0] and 0 <= y < y+h <= bounds[1]):
        raise ValueError(f"Box outside {bounds}: {[x, y, w, h]}")
    return x, y, w, h


def art(root, path, size):
    im = load(root / path, "RGBA")
    lo, hi = im.getchannel("A").getextrema()
    if lo == 255 or hi == 0:
        raise ValueError("Artwork needs a visible subject on transparency")
    return ImageOps.contain(im, size, Image.Resampling.LANCZOS)


def centered(layer, tile, center):
    layer.alpha_composite(tile, (center[0]-tile.width//2, center[1]-tile.height//2))


def cloud(size, tail, colors):
    """Draw just the ink and paper. Mirroring must not reverse type or artwork."""
    w, h = size
    matte = Image.new("L", (w*2, h*2))
    draw = ImageDraw.Draw(matte)
    outline = []
    for i in range(720):
        a = math.tau*i/720
        radius = 0.92 + 0.08*abs(math.sin(7*a))**0.68
        outline.append((w*(0.75 + 0.72*radius*math.cos(a)),
                        h*(0.90 + 0.87*radius*math.sin(a))))
    draw.polygon(outline, 255)
    for x, y, rx, ry in [(1.62, 1.53, 0.119, 0.13), (1.89, 1.79, 0.072, 0.083)]:
        draw.ellipse(((x-rx)*w, (y-ry)*h, (x+rx)*w, (y+ry)*h), 255)
    if tail == "left":
        matte = ImageOps.mirror(matte)
    outer = matte.filter(ImageFilter.MaxFilter(9))
    result = Image.new("RGBA", matte.size, colors["ink"])
    result.putalpha(outer)
    result.paste(colors["paper"], (0, 0, *matte.size), matte)
    return result.resize(size, Image.Resampling.LANCZOS)


def thought(root, item, colors):
    modes = set(item) & {"art", "lines", "sticker"}
    if len(modes) != 1:
        raise ValueError("Choose exactly one of bubble.art, bubble.lines or bubble.sticker")
    x, y, w, h = box_for(item, BUBBLE, CARD)
    layer = Image.new("RGBA", CARD)
    if "sticker" in modes:
        if "tail" in item:
            raise ValueError("A complete sticker already includes its tail")
        centered(layer, art(root, item["sticker"], (w, h)), (x+w//2, y+h//2))
        return layer
    tail = item.get("tail", "right")
    if tail not in ("left", "right") or w < 100 or h < 80:
        raise ValueError("Use left or right for tail and at least a 100×80 bubble box")
    bubble = cloud((w, h), tail, colors)
    inside = (round(w*0.51), round(h*0.50))
    content = (art(root, item["art"], inside) if "art" in modes else
               lettering(root, item, inside, colors["ink"], "bubble"))
    centered(bubble, content, (round(w*(0.375 if tail == "right" else 0.625)), round(h*0.45)))
    layer.alpha_composite(bubble, (x, y))
    return layer


def star(colors):
    result = Image.new("RGBA", CARD)
    draw = ImageDraw.Draw(result)
    tape = tuple((a+b)//2 for a, b in zip(ImageColor.getrgb(colors["ground"]),
                                          ImageColor.getrgb(colors["paper"])))
    draw.polygon([(1155, 375), (1265, 380), (1261, 490), (1150, 485)], tape)
    points = []
    for i in range(10):
        a, r = i*math.pi/5 + 0.04, 52 if i % 2 == 0 else 20
        points.append((1208+r*math.sin(a), 432-r*math.cos(a)))
    draw.polygon(points, colors["accent"])
    return result


def lettering(root, item, size, color, role):
    """Set complete lines before bending them so kerning and shaping survive."""
    lines = item.get("lines")
    if not isinstance(lines, list) or not lines or not all(
        isinstance(s, str) and s.strip() and s.splitlines() == [s] for s in lines
    ):
        raise ValueError(f"{role} needs non-empty lines")
    width, height = size
    cap = {"title": 390, "arc": 66, "bubble": 108, "poem": 88, "caption": 70}[role]
    start = item.get("size", cap)
    step, stretch = item.get("step"), item.get("stretch", 1)
    if not isinstance(start, int) or not 1 <= start <= 2048 or not 0 < stretch <= 4:
        raise ValueError(f"Invalid size or stretch in {role}")
    if step is not None and (not isinstance(step, int) or step <= 0):
        raise ValueError(f"Invalid step in {role}")
    amp = min(round(width * 0.032), height // 6) if role == "arc" else 0
    if "font" in item:
        face = ImageFont.truetype(str(root / item["font"]), 48, index=item.get("index", 0))
    else:
        face = ImageFont.load_default(size=48)
    missing = face.getmask("\U0010ffff")
    for char in sorted(set("".join(lines))):
        if char.isspace() or unicodedata.category(char) in ("Cf", "Mn", "Me"):
            continue
        glyph = face.getmask(char)
        if not glyph.getbbox() or (glyph.size == missing.size and bytes(glyph) == bytes(missing)):
            raise ValueError(f"{role} font lacks glyph {char!r} (U+{ord(char):04X})")

    floor = start if "size" in item else 32
    for px in range(start, floor - 1, -1):
        font = face.font_variant(size=px)
        boxes = [font.getbbox(line) for line in lines]
        advance = step or max(round(px * 1.04), max(
            (a[3] - b[1] + 2 for a, b in zip(boxes, boxes[1:])), default=0))
        if any(a[3] > advance + b[1] for a, b in zip(boxes, boxes[1:])):
            continue
        widths = [round((r - l) * stretch) for l, t, r, b in boxes]
        used = (len(lines) - 1) * advance + boxes[-1][3] - boxes[0][1]
        if min(widths) > 0 and max(widths) <= width and used + 2 * amp <= height:
            break
    else:
        raise ValueError(f"Text overflow or overlap in {role}")

    mask = Image.new("L", size)
    offset = ((height - used) // 2 if role == "bubble" else 0) - boxes[0][1]
    for i, (line, box, w) in enumerate(zip(lines, boxes, widths)):
        l, t, r, b = box
        strip = Image.new("L", (r - l, b - t))
        ImageDraw.Draw(strip).text((-l, -t), line, font=font, fill=255)
        x = (width - w) // 2 if role == "bubble" else 0
        mask.paste(strip.resize((w, b - t), Image.Resampling.LANCZOS), (x, offset + i * advance + t))
    if amp:
        span = max(widths)

        def shift(x):
            return amp * (1 + math.cos(math.tau * 1.15 * x / span))

        mesh = []
        for left in range(0, width, 12):
            right = min(left + 12, width)
            a, b = shift(left), shift(right)
            mesh.append(((left, 0, right, height),
                         (left, -a, left, height - a, right, height - b, right, -b)))
        mask = mask.transform(size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)
    layer = Image.new("RGBA", size, color)
    layer.putalpha(mask)
    return layer


def tissue(colors):
    # Use only the paper's luminance so every hue comes from the photos.
    pattern = ImageOps.autocontrast(load(PAPER, "L"), cutoff=1)
    base = Image.new("RGB", pattern.size, colors["ground"])
    return Image.blend(base, pattern.convert("RGB"), 0.15).resize(CANVAS, Image.Resampling.BICUBIC)


def compose(root, spec, colors=None):
    slots, text = spec["slots"], spec.get("text", {})
    unknown = (slots.keys() - PHOTOS.keys()) | (text.keys() - TEXT.keys())
    if unknown:
        raise ValueError(f"Unknown slots or text: {sorted(unknown)}")
    if not {"hero", "scene"} <= slots.keys():
        raise ValueError("Choose distinct hero and scene photographs")
    if colors is None:
        colors = colors_for(root, spec)
    layers = {"bubble": thought(root, spec["bubble"], colors)}
    if "detail" in slots:
        layers["star"] = star(colors)
    for role, item in text.items():
        bounds = CANVAS if role == "title" else CARD
        x, y, w, h = box_for(item, TEXT[role], bounds)
        key = "light" if role in ("title", "arc") else "ink"
        layer = Image.new("RGBA", bounds)
        if "art" in item:
            if role != "title" or "lines" in item:
                raise ValueError("Use text.title.art for a separate handwritten title")
            tile = art(root, item["art"], (w, h))
            layer.alpha_composite(tile, (x, y+h-tile.height))
        else:
            tile = lettering(root, item, (w, h), colors[item.get("color", key)], role)
            if role == "title":
                y += h - tile.getbbox()[3]
            layer.alpha_composite(tile, (x, y))
        layers[role] = layer

    ground = tissue(colors)
    used = set()
    for role, item in slots.items():
        original = load(root / spec["photos"][item["source"]])
        fingerprint = sample(original)
        if fingerprint in used:
            raise ValueError(f"Repeated source in {role}")
        used.add(fingerprint)
        w, h = PHOTOS[role][2:]
        if role == "backdrop":
            base = fit(original, item, (810, 1080)).filter(ImageFilter.GaussianBlur(30))
            ground = Image.blend(ground, base.resize(CANVAS), 0.24)
            continue
        tile = fit(original, item, (w, h))
        # A faint veil ties together different exposures while retaining the original subjects.
        tile = Image.blend(tile, Image.new("RGB", (w, h), colors["paper"]), 0.065)
        if role == "scene" and "arc" in text:
            shade = Image.linear_gradient("L").point(lambda p: max(0, min(98, p-100))).resize((w, h))
            ink = ImageColor.getcolor(colors[text["arc"].get("color", "light")], "L")
            tile.paste(colors["ink" if ink > 128 else "paper"], (0, 0, w, h), shade)
        layers[role] = tile

    top = layers["hero"].copy()
    top.paste(layers["bubble"], mask=layers["bubble"])
    bottom = Image.new("RGB", CARD, colors["paper"])
    for role in ("scene", "detail"):
        if role in layers:
            bottom.paste(layers[role], PHOTOS[role][:2])
    for role in ("arc", "star", "poem", "caption"):
        if role in layers:
            bottom.paste(layers[role], mask=layers[role])
    pair = ground.copy()
    pair.paste(top, TOP)
    pair.paste(bottom, BOTTOM)
    if "title" in layers:
        pair.paste(layers["title"], mask=layers["title"])
    return {**layers, "backdrop": ground, "top": top, "bottom": bottom, "pair": pair}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--palette", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        root = args.layout.parent
        spec = json.loads(args.layout.read_text(encoding="utf-8"))
        if args.palette:
            print(json.dumps(palette(root, spec["photos"]), indent=2))
            return
        colors = colors_for(root, spec)
        layers = compose(root, spec, colors)
        if args.check:
            print("Layout OK")
            return
        dest = args.output
        dest.mkdir(parents=True, exist_ok=False)
        (dest / "layers").mkdir()
        for key, image in layers.items():
            directory = dest if key in ("pair", "top", "bottom") else dest / "layers"
            image.save(directory / f"{key}.png", dpi=(300, 300))
        layers["pair"].resize((1080, 1440), Image.Resampling.LANCZOS).save(dest / "preview.png")
        (dest / "palette.json").write_text(json.dumps(colors, indent=2) + "\n",
                                           encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
