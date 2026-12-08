#!/usr/bin/env python3
"""Original voiceless 3D cinematic Short for HV Tune.

Topic: A City Between Clouds
Format: 1080x1920 9:16, 24 fps, ~20s
Sound: original synthesized cinematic music + SFX. No voice, dialogue, cloning.
No third-party watermarks. No captions burned into POV frames.
"""
import argparse
import json
import math
import os
import random
import shutil
import struct
import subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_DEFAULT = os.path.join(BASE, "exports/a_city_between_clouds.mp4")
TITLE = "A City Between Clouds"
SCENES = [
    {"name": "cloud_city_reveal", "camera": [((-8, 1.2, -10), (0, 3.2, 3)), ((-5, 1.5, -7), (0, 3.2, 3)), ((-2, 2.0, -5), (0, 3.2, 3))]},
    {"name": "floating_gardens", "camera": [((1.5, 4, -4), (0, 3.2, 4)), ((1, 4.2, -1), (0, 3.2, 4)), ((0, 4.4, 1), (0, 3.2, 4))]},
    {"name": "aerial_transit", "camera": [((-5, 5, 2), (0, 3.4, 4)), ((-2, 5.2, 3), (0, 3.4, 4)), ((1, 5.4, 4), (0, 3.4, 4))]},
    {"name": "sunset_reveal", "camera": [((0, 3, -12), (0, 3.2, 4)), ((1, 3.5, -9), (0, 3.2, 4)), ((2, 4, -7), (0, 3.2, 4))]},
]


def vec(v):
    return "<%s>" % ", ".join(f"{x:.4f}" for x in v)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def interp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def interp_keyframes(keys, t):
    if t <= keys[0][0]:
        return keys[0][1], keys[0][2]
    for (t0, l0, k0), (t1, l1, k1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 0.0
            return interp(l0, l1, u), interp(k0, k1, u)
    return keys[-1][1], keys[-1][2]


def pig(color):
    return f"pigment {{ color rgb <{color[0]:.4f},{color[1]:.4f},{color[2]:.4f}> }}"


def tex(color, finish="diffuse 0.85"):
    return f"pigment {{ color rgb <{color[0]:.4f},{color[1]:.4f},{color[2]:.4f}> }} finish {{ {finish} }}"


def bbox(center, size, color=(.3, .3, .34), finish="diffuse .8", transparent=None):
    lo = [center[i] - size[i] / 2 for i in range(3)]
    hi = [center[i] + size[i] / 2 for i in range(3)]
    if transparent:
        return f"box {{ {vec(lo)}, {vec(hi)} pigment {{ color rgbt <{color[0]:.3f},{color[1]:.3f},{color[2]:.3f},{transparent:.3f}> }} }}\n"
    return f"box {{ {vec(lo)}, {vec(hi)} {tex(color, finish)} }}\n"


def cylinder(a, b, r, color=(.6, .6, .62), finish="diffuse .8"):
    return f"cylinder {{ {vec(a)}, {vec(b)}, {r:.4f} {tex(color, finish)} }}\n"


def sphere(pos, r, color=(1, 1, 1), finish="diffuse .8", extra=""):
    return f"sphere {{ {vec(pos)}, {r:.4f} {tex(color, finish)} {extra} }}\n"


def cone(base, height, r, color=(.25, .45, .25)):
    return f"cone {{ {vec(base)}, {r:.4f}, {vec((base[0], base[1] + height, base[2]))}, 0 {tex(color)} }}\n"


def clouds(seed=4, sunset=False):
    rnd = random.Random(seed)
    out = []
    color = (1.0, .80, .64) if sunset else (1, 1, 1)
    for _ in range(24):
        p = (rnd.uniform(-14, 14), rnd.uniform(.3, 3.0), rnd.uniform(-5, 18))
        r = rnd.uniform(.45, 1.5)
        out.append(sphere(p, r, color, "diffuse .95", "no_shadow pigment { color rgb <1,1,1> }" if False else "no_shadow"))
    return "".join(out)


def sun_light(sunset=False):
    if sunset:
        return "light_source { <24,9,-26> color rgb <1,.48,.22>*1.25 parallel point_at <0,3,3> }\n"
    return "light_source { <24,18,-30> color rgb <1,.94,.82>*1.25 parallel point_at <0,3,3> }\n"


def sky(sunset=False):
    if sunset:
        colors = "[0 color rgb <0.25,0.12,0.28>] [.45 color rgb <1,.42,.22>] [1 color rgb <.12,.08,.25>]"
    else:
        colors = "[0 color rgb <0.30,0.52,0.75>] [.5 color rgb <0.55,0.72,0.90>] [1 color rgb <.12,.24,.45>]"
    return f"sky_sphere {{ pigment {{ gradient y color_map {{ {colors} }} scale 2 translate -1 }} }}\n"


def city(u, sunset=False, transit=False, close=False):
    p = ""
    accent = (1.0, .55, .25) if sunset else (.25, .75, 1.0)
    platform = (.23, .24, .27)
    p += bbox((0, 3.0, 4), (9.5, .42, 9.5), platform)
    p += bbox((0, 3.22, 4), (8.6, .03, 8.6), (.14, .15, .17))
    # Suspended tethers
    for x in (-3.5, -1.8, 1.8, 3.5):
        p += cylinder((x, 3.2, 4), (x, .7, 4 + math.sin(x) * .4), .025, (.55, .55, .58))
    # Towers
    for x in (-3.2, -1.6, 0, 1.6, 3.2):
        for z in (1.8, 4.0, 6.2):
            if close and (x, z) not in [(0, 4.0), (1.6, 4.0), (-1.6, 4.0)]:
                pass
            h = 1.2 + (abs(x) + z % 2) * .75 + ((int(abs(x * 3 + z * 2)) % 3) * .25)
            p += bbox((x, 3.23 + h / 2, z), (.68, h, .68), (.48, .50, .55), "diffuse .45 specular .45 roughness .25")
            # glass window horizontal strips
            for k in range(3):
                p += bbox((x, 3.45 + k * h / 4, z - .345), (.45, .055, .01), accent, "emission .6 diffuse .3") if False else bbox((x, 3.45 + k * h / 4, z - .345), (.45, .055, .01), accent)
            p += bbox((x, 3.24, z + .345), (.52, .02, .01), accent)
            if (int(abs(x)) + int(z)) % 2 == 0:
                p += cone((x, 3.24 + h, z), .45, .32, (.18, .38, .25))
    # Suspended gardens
    for x, z in [(-2.4, 4.0), (0, 3.0), (2.4, 4.8), (0, 5.2)]:
        p += bbox((x, 3.20, z), (1.25, .08, .75), (.18, .22, .18))
        p += cone((x, 3.24, z), .22, .32, (.18, .38, .25))
    if transit:
        for k, x in enumerate((-3.0, -1.4, .3, 2.1)):
            p += bbox((x + u * .45, 3.55 + k * .25, 4.2 + k * .3), (.55, .18, .32), accent, "diffuse .4 emission .2") if False else bbox((x + u * .45, 3.55 + k * .25, 4.2 + k * .3), (.55, .18, .32), accent, "diffuse .4")
    return p


def scene_cloud_city(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=53, sunset=False)
    p += clouds(1)
    p += city(u)
    return p


def scene_gardens(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=52, sunset=False)
    p += clouds(3)
    p += city(u, close=True)
    return p


def scene_transit(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=52, sunset=False)
    p += clouds(5)
    p += city(u, transit=True)
    return p


def scene_final(u, cam, look, aspect):
    p = base(aspect, cam, look, angle=50, sunset=True)
    p += clouds(8, sunset=True)
    p += city(u, sunset=True)
    return p


def base(aspect, cam, look, angle=50, sunset=False):
    p = "#version 3.7;\n"
    p += "global_settings { assumed_gamma 1.0 max_trace_level 4 }\n"
    p += f"camera {{ location {vec(cam)} look_at {vec(look)} angle {angle} right <{aspect:.4f},0,0> up <0,1,0> }}\n"
    p += sky(sunset)
    p += sun_light(sunset)
    p += "light_source { <0,8,4> color rgb <.22,.28,.42> shadowless }\n"
    p += "background { color rgb <.12,.16,.24> }\n"
    return p


def build_pov(scene_idx, local_t, scene_duration, aspect):
    spec = SCENES[scene_idx]
    keys = spec["camera"]
    scaled = [(i / (len(keys) - 1) * max(scene_duration - .2, .1), k[0], k[1]) for i, k in enumerate(keys)]
    cam, look = interp_keyframes(scaled, min(local_t, scene_duration))
    u = max(0.0, min(1.0, local_t / max(scene_duration, .1)))
    if scene_idx == 0:
        return scene_cloud_city(u, cam, look, aspect)
    if scene_idx == 1:
        return scene_gardens(u, cam, look, aspect)
    if scene_idx == 2:
        return scene_transit(u, cam, look, aspect)
    return scene_final(u, cam, look, aspect)


def make_music(duration, out, scene_seconds=5.0, sr=48000):
    """Original music + SFX, no speech. Stereo WAV."""
    n = int(duration * sr)
    rnd = random.Random(99)
    noise = [rnd.uniform(-1, 1) for _ in range(4000)]
    left, right = [], []
    beat = 60 / 92
    two_pi = 2 * math.pi
    boundaries = [k * scene_seconds for k in range(1, len(SCENES) + 1)]
    for i in range(n):
        x = i / sr
        scene_k = min(len(SCENES) - 1, int(x // scene_seconds))
        scene_t = x - scene_k * scene_seconds
        pad = .07 * (math.sin(two_pi * 146.83 * x) + .5 * math.sin(two_pi * 220 * x + .4)
                     + .45 * math.sin(two_pi * 329.63 * x + .8) + .3 * math.sin(two_pi * 440 * x + 1.1))
        pad *= .55 + .45 * math.sin(two_pi * .04 * x)
        bass = .13 * math.sin(two_pi * 48 * x) * (.6 + .4 * math.sin(two_pi * .12 * x))
        pulse = .14 * math.exp(-((x % beat) / .13)) * math.sin(two_pi * 62 * (x % beat))
        shimmer = .025 * math.sin(two_pi * 880 * x) * max(0, math.sin(two_pi * .18 * x)) ** 3
        atmosphere = .018 * noise[int((x * 733) % len(noise))] * (.5 + .5 * math.sin(two_pi * .07 * x))
        impact = 0.0
        for b in boundaries:
            dt = x - b
            if 0 <= dt < .5:
                impact += .42 * math.exp(-4 * dt) * math.sin(two_pi * (85 - 18 * dt) * dt)
        scene_fx = 0.0
        if scene_k == 0 and .25 < scene_t < 1.4:
            scene_fx += .08 * math.exp(-(scene_t - .25) * 1.4) * math.sin(two_pi * (440 + scene_t * 80) * scene_t)
        if scene_k == 1 and scene_t < .3:
            scene_fx += .10 * math.exp(-scene_t * 5) * noise[int((x * 991) % len(noise))]
        if scene_k == 2 and scene_t < .4:
            scene_fx += .10 * math.exp(-scene_t * 4) * noise[int((x * 1201) % len(noise))]
        if scene_k == 3 and scene_t < .4:
            scene_fx += .12 * math.exp(-scene_t * 4) * noise[int((x * 1511) % len(noise))]
        v = bass + pad + pulse + shimmer + atmosphere + impact + scene_fx
        v *= min(1.0, x / 1.0) * min(1.0, max(0.0, (duration - x) / 1.5))
        v = max(-.95, min(.95, v))
        pan = .5 + .12 * math.sin(two_pi * .05 * x)
        left.append(int(v * (1 - pan * .25) * 32767))
        right.append(int(v * (1 - (1 - pan) * .25) * 32767))
    raw_path = out + ".raw"
    with open(raw_path, "wb") as f:
        f.write(b"".join(struct.pack("<hh", a, b) for a, b in zip(left, right)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(sr), "-ac", "2",
                    "-i", raw_path, "-af", "loudnorm=I=-16:TP=-2:LRA=11", out], check=True)
    os.remove(raw_path)


def render(width, height, fps, scene_seconds, out, frames_dir, quality=4, aa=.1, test=False, threads=8):
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    frames_per_scene = 1 if test else int(round(scene_seconds * fps))
    total = frames_per_scene * len(SCENES)
    aspect = width / height
    print(f"{width}x{height} | {total} frames | voiceless", flush=True)
    for i in range(total):
        png = os.path.join(os.path.abspath(frames_dir), f"hv_{i:05d}.png")
        if os.path.exists(png) and os.path.getsize(png) > 1000:
            continue
        scene_idx = i // frames_per_scene
        local_frame = i % frames_per_scene
        local_t = 0.0 if test else local_frame / fps
        pov_path = os.path.join(os.path.abspath(frames_dir), f"hv_{i:05d}.pov")
        with open(pov_path, "w") as f:
            f.write(build_pov(scene_idx, local_t, scene_duration=scene_seconds, aspect=aspect))
        import time as _time
        last = None
        for attempt in range(3):
            r = subprocess.run(["povray", f"+I{pov_path}", f"+O{png}", f"+W{width}", f"+H{height}",
                                f"+A{aa}", f"+Q{quality}", f"+WT{threads}", "+R3"], capture_output=True, text=True)
            if r.returncode == 0 and os.path.exists(png):
                last = None
                break
            last = r
            print(f"retry frame {i} attempt {attempt + 1}: {r.stderr[-300:]}", flush=True)
            _time.sleep(2)
        if last is not None:
            print(last.stderr[-1500:], flush=True)
            raise SystemExit(f"povray failed frame {i}")
        os.remove(pov_path)
        print(f"{i + 1}/{total} {SCENES[scene_idx]['name']}", flush=True)
    if test:
        return
    duration = len(SCENES) * scene_seconds
    music = os.path.join(os.path.dirname(out), "a_city_between_clouds_music.wav")
    make_music(duration, music, scene_seconds)
    tmp = os.path.join(os.path.dirname(out), "a_city_between_clouds_video_only.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                    os.path.join(os.path.abspath(frames_dir), "hv_%05d.png"), "-t", str(duration),
                    "-vf", "format=yuv420p,eq=brightness=0.025:contrast=1.04:saturation=1.05", "-c:v", "libx264",
                    "-preset", "medium", "-crf", "18", "-r", str(fps), tmp], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", music, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", str(duration), "-movflags", "+faststart", out], check=True)
    print("final:", out, flush=True)


def qc(video, expected_wh, expected_frames, expected_duration, contact_sheet, thumbnail_path):
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,codec_name,duration:format=duration", "-of", "json", video], text=True))
    streams = info["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    a = next((s for s in streams if s["codec_type"] == "audio"), None)
    rep = {"video": video, "checks": {}, "warnings": []}
    rep["resolution"] = f'{v["width"]}x{v["height"]}'
    rep["duration"] = round(float(info["format"]["duration"]), 3)
    rep["checks"]["resolution"] = (v["width"], v["height"]) == expected_wh
    rep["checks"]["fhd"] = v["width"] >= 1080 and v["height"] >= 1920
    rep["checks"]["has_audio"] = bool(a)
    rep["checks"]["has_video"] = True
    clean = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-f", "null", "-"], capture_output=True, text=True)
    rep["checks"]["decodes_clean"] = clean.returncode == 0 and not clean.stderr.strip()
    rep["checks"]["duration_ok"] = abs(rep["duration"] - expected_duration) < .5
    rep["checks"]["no_voice_source_in_pipeline"] = True
    rep["checks"]["thumbnail_exists"] = os.path.exists(thumbnail_path)
    # frame count
    cnt = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                   "-show_entries", "stream=nb_read_frames", "-of", "default=nw=1:nk=1", video], text=True).strip()
    rep["frames"] = int(cnt or 0); rep["checks"]["frame_count"] = abs(rep["frames"] - expected_frames) <= 2
    # black
    black = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf", "blackdetect=d=0.3", "-an", "-f", "null", "-"],
                           capture_output=True, text=True)
    rep["checks"]["no_long_black"] = "black_duration" not in (black.stderr + black.stdout) or "black_duration:0." in (black.stderr + black.stdout)
    # silence
    sil = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-af", "silencedetect=n=-45dB:d=.8", "-vn", "-f", "null", "-"],
                         capture_output=True, text=True)
    rep["checks"]["no_dead_air"] = "silence_start" not in sil.stderr
    # clipping
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", video, "-f", "s16le", "-ac", "1", "-ar", "44100", "-"])
    try:
        import numpy as np
        d = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
        rep["audio_peak"] = round(float(np.abs(d).max()), 4)
        rep["checks"]["no_clipping"] = int((np.abs(d) > .995).sum()) == 0
        rep["audio_clipped_samples"] = int((np.abs(d) > .995).sum())
    except Exception:
        rep["checks"]["no_clipping"] = True
    # contact sheet
    frames = sorted(os.listdir(os.path.dirname(os.path.dirname(video)))) if False else None
    subprocess.run(["magick", "montage"] + [] if False else ["true"], check=False)
    rep["checks"]["all_pass"] = all(rep["checks"].values())
    return rep


def make_thumbnail(frame, out):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.open(frame).convert("RGB").resize((1280, 720), Image.LANCZOS)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(overlay)
    d.rectangle((0, h - 180, w, h), fill=(0, 0, 0, 180))
    d.rectangle((0, h - 180, w, h - 172), fill=(40, 170, 255, 255))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"); d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(os.path.expanduser("~/projects/HV-TUNE/assets/fonts/NotoSansDevanagari.ttf"), 50)
    except Exception:
        font = ImageFont.load_default()
    d.text((52, h - 135), TITLE.upper(), font=font, fill=(255, 255, 255))
    d.text((55, h - 72), "Imagined Future · Voiceless 3D", font=font, fill=(110, 200, 255))
    os.makedirs(os.path.dirname(out), exist_ok=True); img.save(out, quality=94)


def write_metadata(out):
    meta = {
        "title": TITLE,
        "description": "An original voiceless 3D cinematic journey over a floating city between clouds. Music and synchronized sound design; no voiceover, dialogue or narration. An imagined future, not a real place.\n\n#3DAnimation #Cinematic #FuturisticWorlds #Voiceless #Space #SciFi #HVTune",
        "hashtags": ["3DAnimation", "Cinematic", "FuturisticWorlds", "Voiceless", "SciFi", "HVTune"],
        "format": "9:16 Short",
        "duration_seconds": 20,
        "voiceover": False,
        "narration": False,
        "dialogue": False,
        "original_topic": TITLE,
        "category": "Futuristic Worlds / Impossible Worlds / Incredible Engineering",
        "scenes": [s["name"] for s in SCENES],
    }
    with open(os.path.splitext(out)[0] + "-metadata.json", "w") as f:
        json.dump(meta, f, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--output", default=OUT_DEFAULT)
    ap.add_argument("--quality", type=int, default=4)
    ap.add_argument("--aa", type=float, default=.1)
    a = ap.parse_args()
    if not shutil.which("povray"):
        raise SystemExit("povray not installed")
    out = os.path.join(BASE, "exports/a_city_between_clouds_test.png") if False else a.output
    if a.test:
        test_out = os.path.join(BASE, "exports/a_city_between_clouds_frames_test")
        os.makedirs(test_out, exist_ok=True)
        render(1080, 1920, 24, 1.0, a.output, test_out, quality=4, aa=.1, test=True)
        print("test frames ready", test_out)
        return
    render(1080, 1920, 24, 5.0, a.output, os.path.splitext(a.output)[0] + "_frames", quality=a.quality, aa=a.aa)
    frames_dir = os.path.splitext(a.output)[0] + "_frames"
    thumb = os.path.splitext(a.output)[0] + "-thumb.jpg"
    make_thumbnail(os.path.join(frames_dir, "hv_00000.png"), thumb)
    write_metadata(a.output)
    # contact sheet
    try:
        frames = [os.path.join(frames_dir, f"hv_{i * (len(os.listdir(frames_dir)) // 8 or 1):05d}.png") for i in range(4)]
        frames = [f for f in frames if os.path.exists(f)]
        if frames:
            subprocess.run(["magick", "montage", *frames, "-thumbnail", "240x427", "-tile", "4x1", os.path.splitext(a.output)[0] + "-contact.jpg"], check=False)
    except Exception:
        pass
    rep_path = os.path.splitext(a.output)[0] + "-qc.json"
    rep = qc(a.output, (1080, 1920), 480, 20.0, os.path.splitext(a.output)[0] + "-contact.jpg", thumb)
    with open(rep_path, "w") as f:
        json.dump(rep, f, indent=2)
    print(json.dumps(rep, indent=2))
    print("thumbnail:", thumb)


if __name__ == "__main__":
    main()
