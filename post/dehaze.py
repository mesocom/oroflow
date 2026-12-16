"""Undo the compositor mist haze on a straight-down Blender shot (frames rendered before --mist-start existed).

    python dehaze.py SHOTDIR CAM_HEIGHT_KM FOV_DEG [--haze 0.5 --start 4 --depth 160 --ground 0.3]

blender_scene.py mixes each pixel toward HAZE_RGB by f = haze * ((d - start) / depth)^2 (quadratic mist), with d
the camera-to-surface distance.  Looking straight down, d is known from the pixel's angle off the axis, so
A = (I - f C) / (1 - f) recovers the image, then it is re-hazed lightly with start = CAM_HEIGHT - 30 km.
Rewrites SHOTDIR/frames/*.png in place (keeps a copy of the originals in SHOTDIR/frames_hazy/).
"""
import glob, os, shutil, sys
import numpy as np
from PIL import Image


def arg(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


shot, H, fov = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
haze, start, depth, zg = arg("--haze", 0.5), arg("--start", 4.0), arg("--depth", 160.0), arg("--ground", 0.3)
C = np.array([0.77, 0.81, 0.87])   # haze colour (0.55, 0.62, 0.72 linear) roughly in display space
frames = sorted(glob.glob(os.path.join(shot, "frames", "*.png")))
keep = os.path.join(shot, "frames_hazy"); os.makedirs(keep, exist_ok=True)
f_old = f_new = None
for p in frames:
    k = os.path.join(keep, os.path.basename(p))
    if not os.path.exists(k):
        shutil.copy(p, k)
    im = Image.open(k); mode = im.mode
    a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    if f_old is None:
        h, w = a.shape[:2]
        fpx = (w / 2) / np.tan(np.radians(fov / 2))
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5)
        d = (H - zg) * np.sqrt(1 + (r / fpx) ** 2)
        f_old = (haze * np.clip((d - start) / depth, 0, 1) ** 2)[..., None]
        f_new = (haze * np.clip((d - (H - 30)) / depth, 0, 1) ** 2)[..., None]
        print(f"haze removed {f_old.min():.2f}-{f_old.max():.2f}, added back {f_new.min():.3f}-{f_new.max():.3f}")
    # the mix happened in linear light before the AgX view transform; undoing it on display values is approximate
    clean = np.clip((a - f_old * C) / (1 - f_old), 0, 1)
    out = clean * (1 - f_new) + f_new * C
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(p)
print(len(frames), "frames")
