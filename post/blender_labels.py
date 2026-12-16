"""Place names and a caption on Blender frames (from blender_scene.py's labels.json).

usage: python blender_labels.py SHOTDIR "TITLE" [--tz America/New_York] [--note "..."] [--skip NAME,NAME]
Reads SHOTDIR/frames/####.png and SHOTDIR/labels.json, writes SHOTDIR/final/####.png.  Runs in lw-local.
"""
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import matplotlib
from PIL import Image, ImageDraw, ImageFont

FONTS = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    shot, title = sys.argv[1:3]
    tz = ZoneInfo(arg("--tz", "America/New_York"))
    note = arg("--note", "CM1 250 m large-eddy simulation, rendered in Blender Cycles")
    skip = set(arg("--skip", "").split(",")) - {""}
    lab = json.load(open(os.path.join(shot, "labels.json")))
    os.makedirs(os.path.join(shot, "final"), exist_ok=True)
    files = sorted(f for f in os.listdir(os.path.join(shot, "frames")) if f.endswith(".png"))
    for n, f in enumerate(files):
        im = Image.open(os.path.join(shot, "frames", f)).convert("RGB")
        W, H = im.size
        s = H / 1080
        big = ImageFont.truetype(os.path.join(FONTS, "DejaVuSans-Bold.ttf"), int(30 * s))
        mid = ImageFont.truetype(os.path.join(FONTS, "DejaVuSans.ttf"), int(22 * s))
        lbl = ImageFont.truetype(os.path.join(FONTS, "DejaVuSans.ttf"), int(21 * s))
        fr = lab["frames"][min(n, len(lab["frames"]) - 1)]
        d = ImageDraw.Draw(im, "RGBA")
        for p, (x, y, z) in zip(lab["places"], fr["xy"]):
            if p["name"] in skip or z <= 0 or not (0.02 * W < x < 0.98 * W and 0.02 * H < y < 0.86 * H):
                continue
            r = 4 * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 210, 120, 230) if p["kind"] == "peak" else (255, 255, 255, 230))
            d.text((x + 8 * s, y - 14 * s), p["name"], font=lbl, fill=(255, 255, 255, 240),
                   stroke_width=max(1, int(2 * s)), stroke_fill=(0, 0, 0, 170))
        t = datetime.fromisoformat(fr["local"]).astimezone(tz)
        when = t.strftime("%-I:%M %p %Z") + f"  ·  model minute {fr['min']:.0f}"
        pad = 18 * s
        tw = max(d.textlength(title, font=big), d.textlength(when, font=mid), d.textlength(note, font=mid))
        y0 = H - pad - 3 * 34 * s
        d.rounded_rectangle([pad, y0 - 10 * s, pad + tw + 28 * s, H - pad + 4 * s], radius=10 * s, fill=(8, 14, 26, 150))
        d.text((pad + 14 * s, y0), title, font=big, fill=(255, 255, 255, 255))
        d.text((pad + 14 * s, y0 + 40 * s), when, font=mid, fill=(220, 230, 245, 255))
        d.text((pad + 14 * s, y0 + 70 * s), note, font=mid, fill=(170, 185, 205, 255))
        im.save(os.path.join(shot, "final", f))
        if n % 100 == 0:
            print(f, flush=True)


if __name__ == "__main__":
    main()
