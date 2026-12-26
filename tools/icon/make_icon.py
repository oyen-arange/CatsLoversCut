#!/usr/bin/env python3
import io
import os
import struct
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/icon/CatsLoversCut.webp"
FONT_DIR = ROOT / "shared/assets/fonts/Inter"
BG = (20, 28, 39)
DARK_BG = (9, 13, 19)
CARD_TOP = (17, 24, 35)
CARD_BOTTOM = (10, 15, 23)
INK = (248, 250, 252)
ACCENT = (56, 189, 248)
MUTED = (168, 179, 196)

ICNS_TYPES = [
    (b"icp4", 16), (b"icp5", 32), (b"icp6", 64),
    (b"ic07", 128), (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024),
    (b"ic11", 32), (b"ic12", 64), (b"ic13", 256), (b"ic14", 512),
]


def load_source():
    return Image.open(SOURCE).convert("RGB")


def rounded_mask(size, radius_fraction=0.22):
    scale = 4
    mask = Image.new("L", (size * scale, size * scale), 0)
    radius = max(1, round(size * scale * radius_fraction))
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, size * scale - 1, size * scale - 1), radius=radius, fill=255
    )
    return mask.resize((size, size), Image.LANCZOS)


def rounded_icon(size, radius_fraction=0.22):
    image = load_source().resize((size, size), Image.LANCZOS).convert("RGBA")
    image.putalpha(rounded_mask(size, radius_fraction))
    return image


def square_icon(size):
    return load_source().resize((size, size), Image.LANCZOS)


def source_background():
    image = load_source()
    strip = 24
    pixels = []
    for box in (
        (0, 0, image.width, strip),
        (0, image.height - strip, image.width, image.height),
        (0, 0, strip, image.height),
        (image.width - strip, 0, image.width, image.height),
    ):
        part = image.crop(box)
        count = part.width * part.height
        data = list(part.get_flattened_data() if hasattr(part, "get_flattened_data") else part.getdata())
        for channel in range(3):
            values = sorted(pixel[channel] for pixel in data)
            pixels.append(values[count // 2])
    return tuple(
        sorted(pixels[channel::3])[len(pixels) // 6] for channel in range(3)
    )


def mark_matte():
    image = load_source()
    background = Image.new("RGB", image.size, source_background())
    diff = ImageChops.difference(image, background)
    red, green, blue = diff.split()
    distance = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    alpha = distance.point(
        lambda value: 0 if value <= 20 else 255 if value >= 56 else round((value - 20) * 255 / 36)
    )
    box = alpha.getbbox()
    if not box:
        raise RuntimeError("no mark found in %s" % SOURCE)
    color = image.crop(box).convert("RGBA")
    color.putalpha(alpha.crop(box))
    return color, alpha.crop(box)


def png_bytes(image):
    out = io.BytesIO()
    image.save(out, "PNG", optimize=True)
    return out.getvalue()


def write_png(path, image):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG", optimize=True)


def write_ico(path, sizes):
    blobs = [png_bytes(rounded_icon(size)) for size in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for size, blob in zip(sizes, blobs):
        entries += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(blob), offset
        )
        offset += len(blob)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(header + entries + b"".join(blobs))


def write_icns(path):
    chunks = []
    for kind, size in ICNS_TYPES:
        blob = png_bytes(rounded_icon(size))
        chunks.append(kind + struct.pack(">I", len(blob) + 8) + blob)
    body = b"".join(chunks)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(b"icns" + struct.pack(">I", len(body) + 8) + body)


def font(weight, size):
    return ImageFont.truetype(str(FONT_DIR / ("Inter-%s.ttf" % weight)), size)


def fit_font(draw, text, max_width, start, weight="Bold", minimum=18):
    size = start
    while size > minimum:
        face = font(weight, size)
        if draw.textlength(text, font=face) <= max_width:
            return face
        size -= 2
    return font(weight, minimum)


def line_height(draw, text, face):
    box = draw.textbbox((0, 0), text, font=face)
    return box[3] - box[1], box[1]


def gradient(size, top, bottom):
    width, height = size
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / (height - 1)
        color = tuple(round(top[c] * (1 - t) + bottom[c] * t) for c in range(3))
        draw.line((0, y, width, y), fill=color)
    return image


def paste_icon(canvas, icon, xy, radius_fraction=0.22):
    x, y = xy
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    pad = round(icon.width * 0.05)
    ImageDraw.Draw(shadow).rounded_rectangle(
        (x - pad, y + pad, x + icon.width + pad, y + icon.height + pad),
        radius=round(icon.width * radius_fraction),
        fill=(0, 0, 0, 120),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(round(icon.width * 0.06)))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(icon, (x, y))


def card(path, size, icon_size, icon_xy, text_x, lines):
    width, height = size
    scale = 2
    canvas = gradient((width * scale, height * scale), CARD_TOP, CARD_BOTTOM).convert("RGBA")
    icon = rounded_icon(icon_size * scale)
    paste_icon(canvas, icon, (icon_xy[0] * scale, icon_xy[1] * scale))
    draw = ImageDraw.Draw(canvas)
    max_width = (width - text_x - 44) * scale
    prepared = []
    for text, start, weight, color, gap in lines:
        face = fit_font(draw, text, max_width, start * scale, weight)
        line_h, offset = line_height(draw, text, face)
        prepared.append((text, face, color, line_h, offset, gap * scale))
    total = sum(p[3] for p in prepared) + sum(p[5] for p in prepared[:-1])
    y = (height * scale - total) // 2
    for text, face, color, line_h, offset, gap in prepared:
        draw.text((text_x * scale, y - offset), text, font=face, fill=color)
        y += line_h + gap
    canvas = canvas.convert("RGB").resize((width, height), Image.LANCZOS)
    write_png(path, canvas)


def write_cards():
    card(
        ROOT / "fastlane/metadata/android/en-US/images/featureGraphic.png",
        (1024, 500), 350, (60, 75), 456,
        [
            ("CatsLoversCut", 88, "Bold", INK, 20),
            ("Free motion graphics editor", 36, "Regular", ACCENT, 12),
            ("No account. No ads. No subscription.", 28, "Regular", MUTED, 0),
        ],
    )
    card(
        ROOT / ".github/social-preview.png",
        (1280, 640), 400, (95, 120), 550,
        [
            ("CatsLoversCut", 116, "Bold", INK, 26),
            ("Free motion graphics editor", 44, "Regular", ACCENT, 16),
            ("No account. No ads. No subscription.", 34, "Regular", MUTED, 0),
        ],
    )
    card(
        ROOT / "site/assets/og.png",
        (1200, 630), 270, (95, 180), 430,
        [
            ("CatsLoversCut", 104, "Bold", INK, 26),
            ("Free video editor for Android,", 38, "Regular", INK, 4),
            ("Mac, Windows and Linux", 38, "Regular", INK, 24),
            ("CLC · Free and open source", 28, "Regular", ACCENT, 0),
        ],
    )


def write_ios():
    folder = ROOT / "ios/App/CatsLoversCut/Assets.xcassets/AppIcon.appiconset"
    write_png(folder / "icon-1024.png", square_icon(1024))
    color, alpha = mark_matte()
    dark = Image.new("RGB", (1024, 1024), DARK_BG)
    scale = 768 / max(color.width, color.height)
    mark = color.resize((round(color.width * scale), round(color.height * scale)), Image.LANCZOS)
    dark.paste(mark, ((1024 - mark.width) // 2, (1024 - mark.height) // 2), mark)
    write_png(folder / "icon-1024-dark.png", dark)
    tinted = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    tinted.putalpha(alpha)
    canvas = Image.new("RGBA", (1024, 1024), (255, 255, 255, 0))
    scale = min(800 / tinted.width, 800 / tinted.height)
    sized = tinted.resize((round(tinted.width * scale), round(tinted.height * scale)), Image.LANCZOS)
    canvas.alpha_composite(sized, ((1024 - sized.width) // 2, (1024 - sized.height) // 2))
    write_png(folder / "icon-1024-tinted.png", canvas)


def write_android():
    res = ROOT / "android/src/main/res"
    color, alpha = mark_matte()
    densities = {"mdpi": 1.0, "hdpi": 1.5, "xhdpi": 2.0, "xxhdpi": 3.0, "xxxhdpi": 4.0}
    for name, density in densities.items():
        size = round(108 * density)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        fit = round(66 * density)
        scale = min(fit / color.width, fit / color.height)
        mark = color.resize((max(1, round(color.width * scale)), max(1, round(color.height * scale))), Image.LANCZOS)
        canvas.alpha_composite(mark, ((size - mark.width) // 2, (size - mark.height) // 2))
        write_png(res / ("mipmap-%s" % name) / "ic_launcher_foreground.png", canvas)

        notify_size = round(24 * density)
        notify = Image.new("RGBA", (notify_size, notify_size), (255, 255, 255, 0))
        nfit = round(20 * density)
        nscale = min(nfit / alpha.width, nfit / alpha.height)
        mask = alpha.resize((max(1, round(alpha.width * nscale)), max(1, round(alpha.height * nscale))), Image.LANCZOS)
        white = Image.new("RGBA", mask.size, (255, 255, 255, 255))
        white.putalpha(mask)
        notify.alpha_composite(white, ((notify_size - mask.width) // 2, (notify_size - mask.height) // 2))
        write_png(res / ("drawable-%s" % name) / "ic_notification.png", notify)


def main():
    os.chdir(ROOT)
    write_ico(ROOT / "windows/CatsLoversCut.ico", [16, 20, 24, 32, 40, 48, 64, 128, 256])
    write_ico(ROOT / "site/assets/favicon.ico", [16, 32, 48, 64])
    write_icns(ROOT / "macos/CatsLoversCut.icns")
    write_png(ROOT / "docs/logo.png", rounded_icon(512))
    write_png(ROOT / "linux/CatsLoversCut.png", rounded_icon(512))
    write_png(ROOT / "fastlane/metadata/android/en-US/images/icon.png", rounded_icon(512))
    write_png(ROOT / "site/assets/logo.png", rounded_icon(192))
    write_png(ROOT / "site/assets/icon-192.png", rounded_icon(192))
    write_png(ROOT / "site/assets/apple-touch-icon.png", square_icon(180).convert("RGBA"))
    write_ios()
    write_android()
    write_cards()
    print("icons written from %s" % SOURCE.relative_to(ROOT))


if __name__ == "__main__":
    main()
