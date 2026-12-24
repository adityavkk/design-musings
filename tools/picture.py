# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2", "pillow>=11"]
# ///
"""Take pictures of a printed object that sit on the page as if they were printed on it.

    uv run tools/picture.py lamps/japanese-lanterns/web/ariake.json --out lamps/japanese-lanterns/img

writes ariake-day.webp, on white paper, and ariake-lit.webp, in a dark room, both seen by the same camera.
Any object in the format of docs/object-files.md will do. It needs uv, and Blender 4.2 or newer on a Mac.

    --size 480x600 --samples 32         a quick draft
    --turn 40 --pitch 20                turn the object to its left, look at it from higher up
    --apart 1 --name ariake-apart       taken apart
    --move 0:0.5 --move 1:1             half of its first move and all of its second
    --room 96x126                       leave room for an object this wide and this tall, in mm: give every
                                        object of a set the same room and small ones look small

For a group, write a small file and pass that instead. Paths start at the file, x and y are mm:

    {"key": "pair", "size": [1600, 900], "pitch": 18, "margin": 0.05,
     "objects": [{"web": "web/ariake.json", "x": -60, "y": 0, "turn": 20},
                 {"web": "web/hozuki.json", "x": 60, "y": 40, "turn": -15, "apart": 0, "move": ["0:1"]}]}

Size, pitch and margin may also come from the command line, which wins. "flame": false leaves the tea light out of an
object, and "look" changes the light of the whole picture, by the names in studio.py.

Only one picture is taken at a time on this machine; a second caller waits for its turn.
"""
import argparse
import fcntl
import json
import os
import pathlib
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image

STUDIO = pathlib.Path(__file__).with_name("studio.py")
BLENDER = os.environ.get("BLENDER", "blender")
LOCK = pathlib.Path.home() / ".cache" / "design-musings-studio.lock"
SHORT_OF_MEMORY = ("insufficient memory", "out of memory", "command buffer", "gpu error")
LENS = 90  # mm, on a frame of 36 mm
KB_PER_MEGAPIXEL = 95  # a picture of 960 x 1200 then stays under 110 kB

PAPER = {"day": "#fafafa", "lit": "#121b18"}
DARKROOM = {
    # expose: brightness of the object. knee: from here on bright tones are squeezed, so that nothing burns
    # out. pool: strength of the light on the floor. glare: how much bright light spills inside the lens.
    "day": {"expose": 1.8, "knee": 0.5, "pool": 1.0, "glare": 0.0},
    "lit": {"expose": 1.2, "knee": 0.25, "pool": 1.4, "glare": 0.08},
}


# The set: which part stands where, and from where we look at it.

def shift(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = x, y, z
    return m


def turned(degrees, axis=(0, 0, 1), pivot=(0, 0, 0)):
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    a, cross = np.radians(degrees), np.cross(np.eye(3), k)
    m = np.eye(4)
    m[:3, :3] += np.sin(a) * cross + (1 - np.cos(a)) * cross @ cross
    m[:3, 3] = np.asarray(pivot) - m[:3, :3] @ pivot
    return m


def placed(web, turn=0.0, apart=0.0, move=(), x=0.0, y=0.0, flame=True):
    """(parts, lights) of one object: every printed copy with its file, colour and place, and where the tea light stands."""
    info = json.loads(web.read_text())
    stand = shift(x, y) @ turned(turn)
    moves = [(info["moves"][int(i)], float(amount)) for i, amount in (m.split(":") for m in move)]
    parts = []
    for part in info["parts"]:
        file = web.parent.parent / "3d-models" / info["key"] / f"{part['name']}.stl"
        for place, away in zip(part["places"], part["explode"]):
            m = np.reshape(place, (4, 4)).T
            for step, amount in moves:
                if part["name"] in step["parts"]:
                    far = amount * step["share"][step["parts"].index(part["name"])]
                    m = shift(*(far * v for v in step["shift"])) @ turned(far * step["turn"], step["axis"], step["pivot"]) @ m
            parts.append({"stl": str(file.resolve()), "colour": part["colour"], "matrix": stand @ shift(*(apart * v for v in away)) @ m})
    up = np.asarray(info.get("stem", (0, 0, 1)), float)
    return parts, [stand @ np.c_[[*info["flame"], 1], [*up, 0]]] if flame else []


def corners(part):
    """Every corner of a part, where it stands in the picture."""
    triangle = np.dtype([("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("pad", "<u2")])
    v = np.fromfile(part["stl"], triangle, offset=84)["corners"].reshape(-1, 3)
    return v @ part["matrix"][:3, :3].T + part["matrix"][:3, 3]


def aim(points, pitch, size, margin):
    """The camera that stands as close as it can while a margin stays free around all points."""
    a = np.radians(pitch)
    right, up, ahead = np.array([[1, 0, 0], [0, np.sin(a), np.cos(a)], [0, np.cos(a), -np.sin(a)]])
    depth, middle, distance = points @ ahead, np.zeros(3), 0
    for axis, pixels in ((right, size[0]), (up, size[1])):
        reach = pixels / max(size) * 18 / LENS * (1 - 2 * margin)  # mm we see to one side, for each mm away
        high, low = (points @ axis - reach * depth).max(), (-points @ axis - reach * depth).max()
        middle += (high - low) / 2 * axis
        distance = max(distance, (high + low) / 2 / reach)
    return {"target": middle.tolist(), "pitch": pitch, "distance": distance, "lens": LENS}


# Taking the raw picture.

def shoot(job, folder):
    """Send a job to Blender when it is our turn, and once more when the graphics card was short of memory."""
    note, raw = folder / "job.json", folder / "raw.npy"
    note.write_text(json.dumps(job))
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for pause in (5, 10, 20, 40, 0):
            raw.unlink(missing_ok=True)
            run = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", STUDIO, "--", note, raw],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            short = any(words in run.stdout.lower() for words in SHORT_OF_MEMORY)
            if raw.exists() and not short:
                return np.load(raw)
            if not short:
                break
            time.sleep(pause)
    raise SystemExit(f"Blender took no picture:\n{run.stdout[-2000:]}")


# The darkroom: from raw light to a picture on the paper of the page.

def linear(colour):
    c = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def encoded(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def squeeze(x, knee):
    """Leave dark tones alone and bend bright ones gently towards white."""
    return np.where(x < knee, x, 1 - (1 - knee) * np.exp(-(np.maximum(x, knee) - knee) / (1 - knee)))


def unsqueeze(y, knee):
    return np.where(y < knee, y, knee - (1 - knee) * np.log((1 - np.maximum(y, knee)) / (1 - knee)))


def ramp(size, width):
    """0 at the border of the picture and 1 further in than `width`, as a share of the picture."""
    x, y = (np.clip((0.5 - abs((np.arange(n) + 0.5) / n - 0.5) - 0.5 / n) / width, 0, 1) for n in size)
    return ((y * y * (3 - 2 * y))[:, None] * (x * x * (3 - 2 * x)))[..., None]


def blur(picture, sigma):
    n = int(3 * sigma) + 1
    bell = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    bell /= bell.sum()
    for _ in range(2):  # once along each side
        length = len(picture) + 2 * n
        wave = np.fft.rfft(picture, length, axis=0) * np.fft.rfft(bell, length)[:, None, None]
        picture = np.fft.irfft(wave, length, axis=0)[n:-n].swapaxes(0, 1)
    return picture


def develop(raw, mode, pixels_per_mm):
    d, size = DARKROOM[mode], raw.shape[1::-1]
    thing, cover, floor = raw[..., :3], np.clip(raw[..., 3:4], 0, 1), raw[..., 4:7]
    paper = unsqueeze(linear(PAPER[mode]), d["knee"])
    change = (floor - 1) * d["pool"] * ramp(size, 0.4 if mode == "lit" else 0.2)
    light = thing * d["expose"] + (1 - cover) * paper * (1 + change)
    if d["glare"]:
        bright = np.clip(light - paper, 0, 6)
        spill = sum(share * blur(bright, mm * pixels_per_mm) for mm, share in ((1, 0.35), (3.5, 0.35), (13, 0.3)))
        light = light + d["glare"] * spill * ramp(size, 0.2)
    return Image.fromarray(np.round(encoded(squeeze(light, d["knee"])) * 255).astype("u1"))


def save(picture, path):
    """The best quality that still loads fast."""
    limit = picture.width * picture.height / 1e6 * KB_PER_MEGAPIXEL * 1000
    for quality in range(92, 40, -4):
        picture.save(path, quality=quality, method=6)
        if path.stat().st_size <= limit:
            return quality


def pair(text):
    return [float(v) for v in text.split("x")]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=pathlib.Path, help="web/<object>.json, or a file that describes a group")
    p.add_argument("--mode", choices=("day", "lit", "both"), default="both")
    p.add_argument("--turn", type=float, help="degrees; 25 for one object, 0 for a group")
    p.add_argument("--pitch", type=float, help="degrees we look down, 12 if nothing is said")
    p.add_argument("--apart", type=float, default=0, help="0 is whole, 1 is taken apart")
    p.add_argument("--move", action="append", default=[], metavar="INDEX:AMOUNT")
    p.add_argument("--room", type=pair, metavar="WxH")
    p.add_argument("--margin", type=float, help="free space on every side, as a share of the picture; 0.16 if nothing is said")
    p.add_argument("--size", type=pair, metavar="WxH", help="960x1200 if nothing is said")
    p.add_argument("--samples", type=int, default=256)
    p.add_argument("--name", help="file name without -day.webp")
    p.add_argument("--type", choices=("webp", "jpg"), default="webp")
    p.add_argument("--out", type=pathlib.Path, default=".")
    a = p.parse_args()

    described = json.loads(a.file.read_text())
    group = described.get("objects")
    for key, usual in (("pitch", 12), ("margin", 0.16), ("size", (960, 1200))):
        if getattr(a, key) is None:
            setattr(a, key, described.get(key, usual) if group else usual)
    if group:
        things = [placed(a.file.parent / o.pop("web"), **o) for o in group]
        whole = turned(a.turn or 0)
    else:
        things = [placed(a.file, apart=a.apart, move=a.move)]
        whole = turned(25 if a.turn is None else a.turn)
    parts, lights = ([one for t in things for one in t[i]] for i in (0, 1))
    for part in parts:
        part["matrix"] = whole @ part["matrix"]
    points = np.concatenate([corners(part) for part in parts])
    sunk = shift(z=max(0, -points[:, 2].min()))  # taken apart, some parts end up below the floor
    for part in parts:
        part["matrix"] = (sunk @ part["matrix"]).tolist()
    points = points + sunk[:3, 3]
    if a.room:
        t = np.linspace(0, 2 * np.pi, 64)
        points = np.stack([np.tile(a.room[0] / 2 * np.cos(t), 2), np.tile(a.room[0] / 2 * np.sin(t), 2), np.repeat([0, a.room[1]], 64)], -1)

    size = [int(v) for v in a.size]
    camera = aim(points, a.pitch, size, a.margin)
    a.out.mkdir(parents=True, exist_ok=True)
    for mode in ("day", "lit") if a.mode == "both" else (a.mode,):
        start = time.time()
        with tempfile.TemporaryDirectory() as folder:
            raw = shoot({"mode": mode, "parts": parts, "lights": [(sunk @ whole @ v)[:3].T.tolist() for v in lights],
                         "camera": camera, "size": size, "samples": a.samples, "look": described.get("look", {}) if group else {}}, pathlib.Path(folder))
        path = a.out / f"{a.name or described.get('key') or a.file.stem}-{mode}.{a.type}"
        quality = save(develop(raw, mode, max(size) * LENS / 36 / camera["distance"]), path)
        print(f"{path.name}: {path.stat().st_size / 1000:.0f} kB at quality {quality}, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
