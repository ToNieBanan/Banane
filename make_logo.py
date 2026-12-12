# -*- coding: utf-8 -*-
"""Generuje logo i ikone Banane z grafiki banana w okularach."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/workspace/imagine_media/banana-profile.png")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def rounded(im, radius):
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], radius, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def main():
    src = Image.open(SRC).convert("RGB")

    # Ikona: kwadrat z bananem, zaokraglone rogi
    icon = src.resize((512, 512), Image.LANCZOS)
    icon = rounded(icon, 96)
    icon.save(os.path.join(HERE, "icon.png"))
    icon.save(os.path.join(HERE, "banane.ico"),
              sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                     (128, 128), (256, 256)])

    # Logo na strone startowa: banan + duzy napis Banane na grafice
    w, h = 1100, 640
    crop = src.crop((80, 240, 1520, 1520)).resize((w, h), Image.LANCZOS)
    crop = crop.filter(ImageFilter.GaussianBlur(0.6))
    # ciemny gradient na dole pod napis
    grad = Image.new("L", (1, h))
    for y in range(h):
        grad.putpixel((0, y), int(200 * max(0, (y - h * 0.45)) / (h * 0.55)))
    black = Image.new("RGB", (w, h), (10, 20, 40))
    crop = Image.composite(black, crop, grad.resize((w, h)))
    d = ImageDraw.Draw(crop)
    font = ImageFont.truetype(FONT, 190)
    text = "Banane"
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=6)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = (w - tw) // 2 - bbox[0], h - th - 70 - bbox[1]
    d.text((x + 6, y + 8), text, font=font, fill=(0, 0, 0), stroke_width=6,
           stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=font, fill=(255, 214, 64), stroke_width=6,
           stroke_fill=(90, 55, 0))
    logo = rounded(crop, 64)
    logo.save(os.path.join(HERE, "logo-banane.png"))
    print("OK icon.png banane.ico logo-banane.png")


if __name__ == "__main__":
    main()
