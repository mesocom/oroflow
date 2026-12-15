"""Render a video of the 3D viewer on npibp's GPU: serve viewer/, run headless Chrome, collect PNG frames.

usage: capture.py OUTDIR "QUERY" [--port 8899] [--timeout 7200]
  QUERY is the viewer query string without render/port, e.g. "case=chatt&view=heli&t0=30&t1=180&mpf=0.25&orbit=20"
Frames land in OUTDIR/NNNNN.png; encode with:  ffmpeg -framerate 30 -i OUTDIR/%05d.png -c:v libx264 -crf 20 -pix_fmt yuv420p out.mp4
"""
import functools
import http.server
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "viewer")


def main():
    out, query = sys.argv[1], sys.argv[2]
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8899
    limit = float(sys.argv[sys.argv.index("--timeout") + 1]) if "--timeout" in sys.argv else 7200
    os.makedirs(out, exist_ok=True)
    done = threading.Event()
    state = {"n": 0, "msg": ""}

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if self.path.startswith("/frame/"):
                with open(os.path.join(out, self.path.split("/")[-1] + ".png"), "wb") as fh:
                    fh.write(body)
                state["n"] += 1
                if state["n"] % 50 == 0:
                    print(f"{state['n']} frames", flush=True)
            elif self.path == "/done":
                state["msg"] = body.decode(errors="replace")
                done.set()
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/index.html?{query}&render=1&port={port}&v={int(time.time())}"
    profile = f"/var/tmp/oroflow-chrome-{os.getpid()}"
    chrome = subprocess.Popen(["flatpak", "run", "com.google.Chrome", "--headless=new", "--use-angle=vulkan",
                               "--enable-features=Vulkan", "--enable-gpu", "--ignore-gpu-blocklist",
                               "--disable-gpu-watchdog", "--js-flags=--expose-gc", f"--user-data-dir={profile}",
                               "--window-size=800,600", url],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    ok = done.wait(limit)
    # flatpak run does not pass signals to the sandboxed browser: stop the Chrome that owns this profile
    for pid in subprocess.run(["pgrep", "-f", "--", f"--user-data-dir={profile}"], capture_output=True, text=True).stdout.split():
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().split(b"\0")
            if cmd and cmd[0].endswith(b"/chrome") and not any(a.startswith(b"--type=") for a in cmd):
                os.kill(int(pid), 15)
        except (OSError, ValueError):
            pass
    try:
        chrome.wait(15)
    except subprocess.TimeoutExpired:
        chrome.kill()
    subprocess.run(["rm", "-rf", profile])
    srv.shutdown()
    print(f"{'done' if ok else 'TIMEOUT'}: {state['n']} frames in {time.time() - t0:.0f} s {state['msg']}")


if __name__ == "__main__":
    main()
