#!/usr/bin/env python3
"""Render one scene of the Black Hole Short on a cloud runner (voiceless 3D)."""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import importlib  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", type=int, required=True)
    ap.add_argument("--width", type=int, default=2160)
    ap.add_argument("--height", type=int, default=3840)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--scene-seconds", type=float, default=5.0)
    ap.add_argument("--seconds", type=float, default=None, help="clip length (default scene-seconds)")
    ap.add_argument("--quality", type=int, default=4)
    ap.add_argument("--aa", type=float, default=0.1)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--module", default="render_black_hole")
    ap.add_argument("--out", default="frames")
    a = ap.parse_args()
    bh = importlib.import_module(a.module)

    seconds = a.seconds if a.seconds is not None else a.scene_seconds
    n = int(round(seconds * a.fps))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    aspect = a.width / a.height
    print(f"scene {a.scene} | {a.width}x{a.height} | {n} frames | voiceless", flush=True)
    for i in range(n):
        png = os.path.join(out, f"scene{a.scene}_{i:04d}.png")
        if os.path.exists(png) and os.path.getsize(png) > 1000:
            continue
        t = i / a.fps
        pov_path = os.path.join(out, f"scene{a.scene}_{i:04d}.pov")
        with open(pov_path, "w") as f:
            f.write(bh.build_pov(a.scene, t, a.scene_seconds, aspect))
        r = subprocess.run(["povray", f"+I{pov_path}", f"+O{png}",
                            f"+W{a.width}", f"+H{a.height}", f"+A{a.aa}", f"+Q{a.quality}",
                            f"+WT{a.threads}", "+R3"], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(png):
            print(r.stderr[-1500:], flush=True)
            raise SystemExit(f"povray failed scene {a.scene} frame {i}")
        os.remove(pov_path)
        if i % 10 == 0:
            print(f"{i}/{n}", flush=True)
    print("scene done:", a.scene, flush=True)


if __name__ == "__main__":
    main()
