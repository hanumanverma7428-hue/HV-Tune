#!/usr/bin/env python3
"""Original voiceless 3D Short: What Happens Inside a Black Hole?

Approach to the horizon + accretion disk + gravitational lensing. The interior is
not shown as fact: known physics ends at the horizon for outside observers and
what happens inside is model-dependent. No voice, dialogue or narration.
"""
import json
import os
import shutil
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import render_short as r  # noqa: E402

TITLE = "What Happens Inside a Black Hole?"
OUT_DEFAULT = os.path.join(BASE, "exports/what_happens_inside_a_black_hole.mp4")

r.SCENES = [
    {"name": "event_horizon_approach", "camera": [((-9, 2.5, -12), (0, .4, 0)), ((-6, 1.8, -9), (0, .4, 0)), ((-3.5, 1.2, -6.5), (0, .4, 0))]},
    {"name": "accretion_disk", "camera": [((-5, 3.5, -8), (0, .2, 0)), ((-3.5, 2.5, -6), (0, .2, 0)), ((-2, 1.4, -4.2), (0, .2, 0))]},
    {"name": "gravitational_lensing", "camera": [((-2.5, .8, -5), (0, .3, 0)), ((-1.4, .5, -3.6), (0, .3, 0)), ((-.8, .3, -2.7), (0, .3, 0))]},
    {"name": "horizon_descent", "camera": [((-6.0, 1.5, -7.0), (0, .2, 0)), ((-4.6, 1.0, -5.6), (0, .2, 0)), ((-3.4, .7, -4.4), (0, .2, 0))]},
]
r.TITLE = TITLE


def stars_shell(n=160, seed=17, near_hole=0.0):
    """Stars; near_hole>0 pulls them into a lensed ring around the hole."""
    import random
    rnd = random.Random(seed)
    out = []
    tints = [(1, 1, 1), (.8, .86, 1), (1, .9, .75), (1, .78, .7)]
    for _ in range(n):
        x = rnd.uniform(-40, 40); y = rnd.uniform(-20, 20); z = rnd.uniform(18, 60)
        if near_hole > 0:
            ang = rnd.uniform(0, 6.283); rad = rnd.uniform(1.8, 3.2)
            x = rad * __import__("math").cos(ang); y = rad * __import__("math").sin(ang) * .55
        out.append(r.sphere((x, y, z), rnd.uniform(.02, .07), rnd.choice(tints),
                            "diffuse .2", "no_shadow"))
    return "".join(out)


def black_hole(radius=1.0, disk=True, ring=True, glow=1.0):
    p = ""
    # Event horizon: absorbs all light (appears black).
    p += (f"sphere {{ <0,0,0>, {radius:.3f} pigment {{ color rgb <0,0,0> }} "
          "finish { diffuse 0 ambient 0 } no_shadow }\n")
    if disk:
        # Layered accretion disk: hot inner bands -> cooler outer bands.
        n = 9
        for k in range(n):
            rr = radius * (1.35 + k * .17)
            thick = radius * (.055 - k * .004)
            heat = 1.0 - k / (n - 1)
            col = (1.0, .38 + .55 * heat, .06 + .5 * heat)
            tex = (f"pigment {{ granite color_map {{ [0 color rgb <{col[0]:.2f},{col[1]:.2f},{col[2]:.2f}>*{glow:.3f}] "
                   f"[.6 color rgb <{min(1,col[0]):.2f},{min(1,col[1]*.8):.2f},{col[2]*.6:.2f}>*{glow:.3f}] "
                   "[1 color rgb <0,0,0>] } scale .8 turbulence .35 } finish { diffuse .35 }")
            p += f"torus {{ {rr:.3f}, {max(thick, .015):.3f} {tex} rotate <72,0,{k*3:.1f}> no_shadow }}\n"
        # Doppler-bright approaching side.
        p += (f"torus {{ {radius*1.6:.3f}, {radius*0.045:.3f} "
              f"pigment {{ color rgb <1.0,.92,.70>*{glow:.3f} }} "
              "finish { diffuse .25 } rotate <72,0,0> translate <-0.22,0,0> no_shadow }\n")
        # Soft bloom: transparent shells around the disk.
        for k in range(12):
            import math as _m
            ang = k / 12 * 2 * _m.pi
            pos = (1.9 * _m.cos(ang), .15 * _m.sin(ang * 2), 1.9 * _m.sin(ang))
            p += (f"sphere {{ <{pos[0]:.3f},{pos[1]:.3f},{pos[2]:.3f}>, .55 "
                  f"pigment {{ color rgbt <1.0,.55,.2,{0.85:.2f}> }} finish {{ diffuse .1 }} "
                  "hollow no_shadow }\n")
    if ring:
        # Photon ring: thin bright circle right outside the horizon.
        for k, rr in enumerate((1.10, 1.16, 1.22)):
            p += (f"torus {{ {radius*rr:.3f}, {radius*(0.012 + k*0.004):.3f} "
                  f"pigment {{ color rgb <1.0,.88,.62>*{glow:.3f} }} finish {{ diffuse .2 }} "
                  "rotate <90,0,0> no_shadow }\n")
    return p


def lights(disk=True):
    p = "light_source { <-6,9,-10> color rgb <.75,.82,1.0>*0.55 parallel point_at <0,0,0> }\n"
    if disk:
        p += "light_source { <-2,1.2,-3> color rgb <1,.55,.2>*0.8 fade_distance 9 fade_power 2 }\n"
        p += "light_source { <2.2,.8,-2.6> color rgb <1,.4,.1>*0.5 fade_distance 9 fade_power 2 }\n"
    return p


def base(aspect, cam, look, angle=50, disk=True):
    p = "#version 3.7;\n"
    p += "global_settings { assumed_gamma 1.0 max_trace_level 4 }\n"
    p += f"camera {{ location {r.vec(cam)} look_at {r.vec(look)} angle {angle} right <{aspect:.4f},0,0> up <0,1,0> }}\n"
    p += "background { color rgb <.005,.006,.012> }\n"
    p += ("sky_sphere { pigment { gradient y color_map { "
          "[0 color rgb <0.02,0.015,0.045>] [.5 color rgb <0.012,0.012,0.03>] [1 color rgb <0.03,0.02,0.05>] "
          "} scale 2 translate -1 } }\n")
    p += ("sky_sphere { pigment { bozo color_map { [0 color rgbt <0,0,0,1>] [0.55 color rgbt <0.16,0.10,0.30,0.72>] "
          "[1 color rgbt <0.05,0.10,0.25,0.80>] } scale 1.6 turbulence .5 } }\n")
    p += stars_shell()
    p += lights(disk)
    return p


def scene_approach(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=52, disk=True)
    p += black_hole(radius=1.0 + u * .15, disk=True, ring=True, glow=.8 + u * .25)
    return p


def scene_disk(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=50, disk=True)
    p += black_hole(radius=1.1, disk=True, ring=True, glow=1.0)
    return p


def scene_lensing(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=48, disk=True)
    p += stars_shell(90, 33, near_hole=u)
    p += black_hole(radius=1.35, disk=True, ring=True, glow=.9)
    return p


def scene_descent(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=50, disk=True)
    p += black_hole(radius=1.6, disk=True, ring=True, glow=.7 * (1 - u * .5))
    return p


def build_pov(scene_idx, local_t, scene_duration, aspect):
    spec = r.SCENES[scene_idx]
    keys = spec["camera"]
    scaled = [(i / (len(keys) - 1) * max(scene_duration - .2, .1), k[0], k[1]) for i, k in enumerate(keys)]
    cam, look = r.interp_keyframes(scaled, min(local_t, scene_duration))
    u = max(0.0, min(1.0, local_t / max(scene_duration, .1)))
    if scene_idx == 0:
        return scene_approach(u, cam, look, aspect)
    if scene_idx == 1:
        return scene_disk(u, cam, look, aspect)
    if scene_idx == 2:
        return scene_lensing(u, cam, look, aspect)
    return scene_descent(u, cam, look, aspect)


def make_thumbnail(frame, out):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.open(frame).convert("RGB").resize((1280, 720), Image.LANCZOS)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(overlay)
    d.rectangle((0, h - 175, w, h), fill=(0, 0, 0, 195))
    d.rectangle((0, h - 175, w, h - 167), fill=(255, 140, 35, 255))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"); d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(os.path.expanduser("~/projects/HV-TUNE/assets/fonts/NotoSansDevanagari.ttf"), 44)
    except Exception:
        font = ImageFont.load_default()
    d.text((52, h - 135), "BLACK HOLE", font=font, fill=(255, 255, 255))
    d.text((55, h - 72), "What Happens Inside? · Voiceless 3D", font=font, fill=(255, 190, 110))
    os.makedirs(os.path.dirname(out), exist_ok=True); img.save(out, quality=94)


def write_metadata(out):
    meta = {
        "title": TITLE,
        "description": (
            "An original voiceless 3D visualization of a journey toward a black hole. What happens inside is not shown as fact: "
            "for an outside observer, information about what crosses the horizon is not returned; what an infalling observer experiences is model-dependent, "
            "and tidal effects depend strongly on the black hole's mass. No voiceover, dialogue or narration; music + synchronized SFX only.\n\n"
            "#Space #BlackHole #Science #3DAnimation #Cinematic #Voiceless #HVTune"
        ),
        "hashtags": ["Space", "BlackHole", "Science", "3DAnimation", "Cinematic", "Voiceless", "HVTune"],
        "format": "9:16 Short",
        "duration_seconds": 20,
        "voiceover": False, "narration": False, "dialogue": False,
        "scientific_accuracy": "Approach/horizon visualized carefully; interior not claimed. Outcomes model-dependent.",
        "scenes": [s["name"] for s in r.SCENES],
    }
    with open(os.path.splitext(out)[0] + "-metadata.json", "w") as f:
        json.dump(meta, f, indent=2)


def main():
    if not shutil.which("povray"):
        raise SystemExit("povray not installed")
    out = os.path.abspath(os.environ.get("OUT", OUT_DEFAULT))
    frames_dir = os.path.splitext(out)[0] + "_frames"
    r.build_pov = build_pov
    r.render(1080, 1920, 24, 5.0, out, frames_dir, quality=int(os.environ.get("QUALITY", "4")), aa=.1, threads=int(os.environ.get("THREADS", "2")))
    thumb = os.path.splitext(out)[0] + "-thumb.jpg"
    make_thumbnail(os.path.join(os.path.abspath(frames_dir), "hv_00000.png"), thumb)
    write_metadata(out)
    contact = os.path.splitext(out)[0] + "-contact.jpg"
    try:
        picks = [os.path.join(os.path.abspath(frames_dir), f"hv_{i * 120:05d}.png") for i in range(4)]
        picks = [p for p in picks if os.path.exists(p)]
        if picks:
            subprocess.run(["magick", "montage", *picks, "-thumbnail", "240x427", "-tile", "4x1", contact], check=False)
    except Exception:
        pass
    rep = r.qc(out, (1080, 1920), 480, 20.0, contact, thumb)
    rep_path = os.path.splitext(out)[0] + "-qc.json"
    with open(rep_path, "w") as f:
        json.dump(rep, f, indent=2)
    print(json.dumps(rep, indent=2))
    print("thumbnail:", thumb)


if __name__ == "__main__":
    main()
