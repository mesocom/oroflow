"""Assemble the artifact site in renders/site from site/, viewer/, renders/web/<case> and renders/media.

usage: build_site.py CASE_ID=WEBDIR [CASE_ID=WEBDIR ...]
Binary .gz files become {"encoding":"gzip+base64","data":...} JSON (the artifact host serves web types only).
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys

WEB_MAX = 4 * 2**20  # videos bigger than this are re-encoded at 1280 px (the artifact limit is 64 MiB)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "renders", "site")


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(os.path.join(ROOT, "site", "index.html"), OUT)
    shutil.copy(os.path.join(ROOT, "viewer", "viewer.js"), OUT)
    shutil.copytree(os.path.join(ROOT, "viewer", "vendor"), os.path.join(OUT, "vendor"))
    media = os.path.join(ROOT, "renders", "media")
    os.makedirs(os.path.join(OUT, "media"))
    # copy exactly the media files the page references
    html = open(os.path.join(ROOT, "site", "index.html")).read()
    wanted = sorted(set(re.findall(r'media/([\w.-]+\.(?:mp4|jpg|png))', html)))
    missing = [f for f in wanted if not os.path.exists(os.path.join(media, f))]
    if missing:
        sys.exit("missing media: " + ", ".join(missing))
    for f in wanted:
        src, dst = os.path.join(media, f), os.path.join(OUT, "media", f)
        if f.endswith(".mp4") and os.path.getsize(src) > WEB_MAX:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", "scale=1280:-2",
                            "-c:v", "libx264", "-crf", "27", "-preset", "slow", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", "-an", dst], check=True)
        else:
            shutil.copy(src, dst)
    for spec in sys.argv[1:]:
        cid, src = spec.split("=", 1)
        dst = os.path.join(OUT, "data", cid)
        os.makedirs(os.path.join(dst, "frames"))
        for dp, _, fs in os.walk(src):
            for f in fs:
                p = os.path.join(dp, f)
                rel = os.path.relpath(p, src)
                if f.endswith(".bin.gz"):
                    q = os.path.join(dst, rel[: -len(".bin.gz")] + ".json")
                    with open(p, "rb") as fh, open(q, "w") as out:
                        json.dump({"encoding": "gzip+base64", "data": base64.b64encode(fh.read()).decode()}, out)
                elif f == "manifest.json":
                    m = json.load(open(p))
                    m["ext"] = "json"
                    json.dump(m, open(os.path.join(dst, f), "w"))
                else:
                    shutil.copy(p, os.path.join(dst, rel))
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    n = sum(len(fs) for _, _, fs in os.walk(OUT))
    print(f"{n} files, {total / 2**20:.1f} MiB in {OUT}")


if __name__ == "__main__":
    main()
