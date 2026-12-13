#!/usr/bin/env python3
"""Create a synthetic, redistributable diptych demo without personal photographs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


def gradient(size, top, bottom):
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    for y in range(size[1]):
        t = y / max(1, size[1] - 1)
        color = tuple(round(a * (1 - t) + b * t) for a, b in zip(top, bottom))
        draw.line((0, y, size[0], y), fill=color)
    return image


def label(image, text):
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=22)
    draw.rectangle((15, 15, image.width - 15, 55), fill="#fff9ed")
    draw.text((28, 23), "SYNTHETIC / " + text, font=font, fill="#41463d")


def create_sources(directory):
    directory.mkdir(parents=True, exist_ok=True)

    lake = gradient((1200, 900), (139, 186, 208), (32, 78, 101))
    draw = ImageDraw.Draw(lake)
    for y in range(105, 900, 37):
        draw.line((0, y, 1200, y - 18), fill="#b2cbd0", width=3)
    for x, y in ((220, 560), (590, 390), (870, 500), (1050, 280)):
        draw.ellipse((x - 60, y + 45, x + 62, y + 72), fill="#6d8d77")
        draw.line((x, y + 52, x, y - 30), fill="#485e52", width=6)
        draw.ellipse((x - 16, y - 48, x + 16, y - 14), fill="#a17199")
    label(lake, "LAKE / LANDSCAPE")
    lake.save(directory / "landscape.jpg", quality=95)

    hike = gradient((850, 1200), (145, 173, 131), (51, 89, 67))
    draw = ImageDraw.Draw(hike)
    draw.polygon(((0, 230), (260, 110), (630, 400), (850, 270), (850, 1200), (0, 1200)), fill="#66865c")
    draw.polygon(((50, 1200), (410, 700), (500, 540), (400, 260), (470, 230), (580, 560), (510, 760), (200, 1200)), fill="#d1bc8b")
    for x, y in ((190, 390), (600, 530)):
        draw.rectangle((x, y, x + 110, y + 90), fill="#e1ce91")
        draw.polygon(((x - 12, y), (x + 55, y - 55), (x + 122, y)), fill="#b5684d")
    for x, y in ((440, 775), (290, 1010)):
        draw.ellipse((x - 18, y - 70, x + 18, y - 34), fill="#ddc6ad")
        draw.rectangle((x - 26, y - 34, x + 26, y + 45), fill="#f6f1dd")
        draw.line((x - 13, y + 45, x - 27, y + 110), fill="#394b42", width=16)
        draw.line((x + 13, y + 45, x + 32, y + 107), fill="#394b42", width=16)
    label(hike, "HIKING / PORTRAIT")
    hike.save(directory / "hiking.jpg", quality=95)

    road = gradient((850, 1200), (227, 164, 114), (113, 55, 40))
    draw = ImageDraw.Draw(road)
    draw.polygon(((340, 710), (510, 710), (850, 1200), (0, 1200)), fill="#363a36")
    for i in range(7):
        x, y = 120 + i * 43, 180 + i * 76
        draw.line((x, y, x, 1060 - i * 40), fill="#333b35", width=max(2, 9 - i))
        draw.arc((x - 78, y - 50, x + 78, y + 70), 180, 330, fill="#333b35", width=max(2, 7 - i))
        draw.ellipse((x + 63, y - 16, x + 76, y - 3), fill="#fff1b7")
    for x, y, w in ((110, 1050, 180), (550, 1060, 180), (350, 900, 120), (540, 835, 83)):
        draw.rounded_rectangle((x, y, x + w, y + w // 2), radius=12, fill="#263534")
        draw.line((x + 12, y + w // 3, x + w - 12, y + w // 3), fill="#e27552", width=5)
    label(road, "DUSK / PORTRAIT")
    road.save(directory / "portrait.jpg", quality=95)

    city = gradient((1200, 680), (235, 201, 160), (182, 125, 113))
    draw = ImageDraw.Draw(city)
    for x, width, height in ((70, 70, 180), (210, 90, 290), (350, 60, 210), (460, 120, 340), (650, 100, 240), (810, 160, 400), (1020, 120, 310)):
        draw.rectangle((x, 600 - height, x + width, 680), fill="#645d57")
        draw.rectangle((x + width - 15, 600 - height, x + width, 680), fill="#ca956c")
    label(city, "CITY / DETAIL")
    city.save(directory / "detail.jpg", quality=95)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--right-panel", choices=("wash", "photo"), default="wash",
                        help="Use the lake ink wash (default) or an inset detail photograph.")
    args = parser.parse_args()
    destination = args.output_dir.expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / "layout.json").exists() or (destination / "postcard-demo.png").exists():
        parser.error("Demo output exists; choose a new --output-dir to preserve existing work.")

    skill_dir = Path(__file__).resolve().parent.parent
    spec = json.loads((skill_dir / "assets" / "layout.example.json").read_text(encoding="utf-8"))
    create_sources(destination / "photos")
    if args.right_panel == "wash":
        art_path = destination / "art" / "panel-wash.png"
        art_path.parent.mkdir(exist_ok=True)
        shutil.copyfile(skill_dir / "assets" / "demo-lake-wash.png", art_path)
    else:
        panel = next(layer for layer in spec["layers"] if layer["id"] == "lower-art")
        panel.update(path="photos/detail.jpg", box=[0.589, 0.650, 0.229, 0.098], fit="cover")
    spec["fonts"] = {}
    replacements = {
        "upper-title": "Field notes",
        "upper-label": "Synthetic demo",
        "lake-note": "The path ends at the lake.\nTwo flowers on the water.",
    }
    for layer in spec["layers"]:
        if layer["type"] == "text":
            layer["text"] = replacements[layer["id"]]
            layer.pop("font", None)
            layer["font_size"] = min(layer["font_size"], 20)
    spec_path = destination / "layout.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    subprocess.run(
        [sys.executable, str(skill_dir / "scripts" / "render.py"), "--spec", str(spec_path), "--output", str(destination / "postcard-demo.png")],
        check=True,
    )
    print("Editable demo: " + str(spec_path))


if __name__ == "__main__":
    main()
