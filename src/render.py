"""Render the animated bumpers (فواصل) from the layers made by extract_layers.py.

Each bumper starts on black, the light beam sweeps in and the neon shapes
ignite one after another, the scene breathes for a few seconds, then the
light carries everything out again and it ends on black, so the clip can be
cut between any two segments.

  variant a  (orange on the left):  light enters from the orange end and
             sweeps across; it leaves the same way.
  variant b  (orange on the right): light bursts out of the bright core;
             at the end everything collapses back into it.

Run:  python3 src/render.py                      # all bumpers, both formats
      python3 src/render.py --variant a --format 16x9
      python3 src/render.py --stills 0.5,1,3,5.2  # preview frames only
"""
import argparse
import math
import multiprocessing as mp
import os
import subprocess

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
OUTPUT = os.path.join(ROOT, "output")

FPS = 30
DURATION = 6.0

# canvas (working space, in source pixels) and output size per format
FORMATS = {
    "16x9": dict(canvas=(2000, 1125), out=(1920, 1080)),
    "21x9": dict(canvas=(2000, 858), out=(2000, 858)),
}

# timeline, seconds
IN_START, IN_END = 0.0, 1.55      # light sweeps in
OUT_START, OUT_END = 4.35, 5.85   # light sweeps out
POP = 0.55                        # a shape's ignition
FADE = 0.38                       # a shape's switch-off


# ---------------------------------------------------------------- easing ---
def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_in_out(x):
    x = clamp01(x)
    return np.where(x < 0.5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2)


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def back_out(x, k=1.9):
    x = clamp01(x)
    return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2


def hash01(*vals):
    h = 0
    for v in vals:
        h = (h * 1000003 + int(v) * 2654435761 + 97) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 2246822519) & 0xFFFFFFFF
    h ^= h >> 13
    return (h & 0xFFFFFF) / float(0x1000000)


def neon_on(q, seed, rate=16):
    """Brightness of a neon tube igniting, q = 0..1 over the ignition."""
    if q <= 0:
        return 0.0
    if q >= 0.62:
        return 1.0 + 0.55 * math.exp(-((q - 0.72) / 0.11) ** 2)  # settle flash
    step = int(q * rate)
    chance = 0.22 + 0.9 * q
    return 1.0 if hash01(seed, step) < chance else 0.08


# ----------------------------------------------------------------- scene ---
class Scene:
    def __init__(self, variant, fmt):
        self.variant = variant
        spec = FORMATS[fmt]
        self.cw, self.ch = spec["canvas"]
        self.ow, self.oh = spec["out"]
        self.os = self.ow / self.cw

        d = np.load(os.path.join(BUILD, f"layers_{variant}.npz"))
        plate = d["plate"]
        sh, sw = plate.shape[:2]
        self.plate = self._extend_plate(plate)
        self.dy_plate = (self.ch - sh) / 2.0
        self.core = d["beam_core"] + np.array([0, self.dy_plate], np.float32)
        self.dir = d["beam_dir"].astype(np.float32)
        self.nrm = np.array([-self.dir[1], self.dir[0]], np.float32)

        rng = np.random.default_rng(7 if variant == "a" else 11)
        self.sprites = []
        for i in range(int(d["n_sprites"])):
            data = d[f"s{i}_data"].astype(np.float32)
            origin = d[f"s{i}_origin"].copy()
            center = d[f"s{i}_center"].copy()
            # top group sticks to the top edge, bottom group to the bottom edge
            dy = 0.0 if center[1] < sh / 2 else float(self.ch - sh)
            origin[1] += dy
            center[1] += dy
            sides = self._anchored_sides(data, d[f"s{i}_origin"], sw, sh)
            pivot = center.copy()
            if "top" in sides:
                pivot[1] = 0
            if "bottom" in sides:
                pivot[1] = self.ch
            if "left" in sides:
                pivot[0] = 0
            if "right" in sides:
                pivot[0] = self.cw
            self.sprites.append(dict(
                data=data, origin=origin, center=center, pivot=pivot, sides=sides,
                size=float(d[f"s{i}_size"]),
                rot0=float(rng.uniform(18, 38) * rng.choice([-1, 1])),
                spin_out=float(rng.uniform(25, 60) * rng.choice([-1, 1])),
                jitter_in=float(rng.uniform(0.0, 0.14)),
                jitter_out=float(rng.uniform(0.0, 0.12)),
                f1=float(rng.uniform(0.18, 0.35)), f2=float(rng.uniform(0.15, 0.3)),
                p1=float(rng.uniform(0, 6.28)), p2=float(rng.uniform(0, 6.28)),
                amp=float(rng.uniform(2.5, 5.5)),
                glitch=float(rng.uniform(2.1, 4.0)) if rng.random() < 0.3 else None,
                seed=int(rng.integers(1, 1 << 30)),
            ))
            s = self.sprites[-1]
            s["w"] = float(self.wave_coord(s["center"][None, :])[0])

        self._build_streaks(rng)
        self._build_particles(rng)
        self._build_flow(rng)

        # time each shape ignites / switches off: when the light front reaches it
        tt = np.linspace(0, DURATION, 3001)
        fin = np.array([self.front_in(t) for t in tt])
        fout = np.array([self.front_out(t) for t in tt])
        for s in self.sprites:
            k = np.argmax(fin >= s["w"] - 120) if np.any(fin >= s["w"] - 120) else -1
            s["t_on"] = float(tt[k]) + s["jitter_in"]
            if variant == "a":
                hit = fout >= s["w"] - 220
            else:
                hit = (fout <= s["w"] + 260) & (tt > OUT_START)
            k = np.argmax(hit) if np.any(hit) else len(tt) - 1
            s["t_off"] = float(tt[k]) + s["jitter_out"]

        # output pixel grid
        xs = np.arange(self.ow, dtype=np.float32) + 0.5
        ys = np.arange(self.oh, dtype=np.float32) + 0.5
        self.gx, self.gy = np.meshgrid(xs, ys)
        cxs = np.linspace(0, self.ow, 97, dtype=np.float32)
        cys = np.linspace(0, self.oh, 55, dtype=np.float32)
        self.cgx, self.cgy = np.meshgrid(cxs, cys)

    # ------------------------------------------------------------ setup ---
    def _extend_plate(self, plate):
        sh, sw = plate.shape[:2]
        top = (self.ch - sh) // 2
        bot = self.ch - sh - top
        if top == 0 and bot == 0:
            return plate
        pad = cv2.copyMakeBorder(plate, top, bot, 0, 0, cv2.BORDER_REFLECT)
        soft = cv2.GaussianBlur(pad, (0, 0), 45, borderType=cv2.BORDER_REFLECT)
        y = np.arange(self.ch, dtype=np.float32)
        dist = np.maximum(top - y, y - (top + sh - 1)).clip(0)
        ramp = smooth(dist / max(top, 1))[:, None, None]
        ext = pad * (1 - ramp) + soft * ramp
        return (ext * (1 - 0.35 * ramp)).astype(np.float32)

    def _anchored_sides(self, data, origin, sw, sh):
        x0, y0 = origin.astype(int)
        h, w = data.shape[:2]
        mag = np.abs(data).max(2)
        sides = []
        if y0 <= 0 and mag[0].max() > 0.04:
            sides.append("top")
        if y0 + h >= sh and mag[-1].max() > 0.04:
            sides.append("bottom")
        if x0 <= 0 and mag[:, 0].max() > 0.04:
            sides.append("left")
        if x0 + w >= sw and mag[:, -1].max() > 0.04:
            sides.append("right")
        return sides

    def _build_streaks(self, rng):
        """Fine light filaments that stream along the beam."""
        self.sw_, self.sh_ = 4096, 1600
        layers = []
        for n, spread in ((300, 150), (160, 230)):
            tex = np.zeros((self.sh_, self.sw_), np.float32)
            for _ in range(n):
                v = float(np.clip(rng.normal(0, spread), -760, 760)) + self.sh_ / 2
                u = float(rng.uniform(0, self.sw_))
                length = float(rng.uniform(150, 1000))
                tilt = float(rng.normal(0, 0.03)) * length
                a = float(rng.uniform(0.15, 1.0) ** 2)
                for off in (-self.sw_, 0):
                    cv2.line(tex, (int(u + off), int(v)), (int(u + off + length), int(v + tilt)),
                             a, 1, cv2.LINE_8)
            pad = 300
            tex = np.concatenate([tex[:, -pad:], tex, tex[:, :pad]], 1)
            tex = cv2.GaussianBlur(tex, (0, 0), sigmaX=45, sigmaY=1.7)[:, pad:-pad]
            tex /= np.percentile(tex[tex > 0], 99.7)
            layers.append(np.clip(tex, 0, 1.5).astype(np.float32))
        self.streaks = layers

    def _build_particles(self, rng):
        n = 110
        self.parts = dict(
            u=rng.uniform(-1500, 1500, n), v=rng.normal(0, 150, n),
            speed=rng.uniform(40, 200, n), sway=rng.uniform(6, 26, n),
            sf=rng.uniform(0.15, 0.5, n), sp=rng.uniform(0, 6.28, n),
            big=rng.random(n) < 0.22, bright=rng.uniform(0.35, 1.0, n),
            tw=rng.uniform(0.8, 2.6, n), tp=rng.uniform(0, 6.28, n),
        )

    def _build_flow(self, rng):
        k = 6
        self.flow = dict(
            ang=rng.uniform(0, 2 * np.pi, k), wl=rng.uniform(500, 1500, k),
            amp=rng.uniform(4, 10, k), spd=rng.uniform(0.25, 0.7, k),
            ph=rng.uniform(0, 2 * np.pi, k), dang=rng.uniform(0, 2 * np.pi, k),
        )

    # ------------------------------------------------------- choreography ---
    def wave_coord(self, pts):
        """Distance of canvas points from where the light starts."""
        rel = pts - self.core
        u = rel @ self.dir
        v = rel @ self.nrm
        if self.variant == "a":
            return u + 0.28 * np.abs(v)
        return np.sqrt(u ** 2 + (2.2 * v) ** 2)

    def front_in(self, t):
        x = (t - IN_START) / (IN_END - IN_START)
        if self.variant == "a":
            return -1250 + 2750 * float(ease_in_out(x))
        return -250 + 2300 * float(ease_out(x) * 0.65 + ease_in_out(x) * 0.35)

    def front_out(self, t):
        x = (t - OUT_START) / (OUT_END - OUT_START)
        if self.variant == "a":
            return -1450 + 2950 * float(ease_in_out(x))
        return 2050 - 2350 * float(ease_in_out(x))

    def visibility(self, w, t):
        soft = 380.0
        vin = smooth((self.front_in(t) - w) / soft)
        if self.variant == "a":
            vout = 1 - smooth((self.front_out(t) - w + soft) / soft)
        else:
            vout = smooth((self.front_out(t) - w + soft) / soft) if t > OUT_START else 1.0
        return vin * vout

    def camera(self, t):
        """Slow push-in about the beam core; sprites get more for parallax."""
        x = t / DURATION
        base = 1.0 + 0.05 * float(smooth(x))
        par = 1.0 + 0.085 * float(smooth(x))
        drift = np.array([-14.0, 6.0], np.float32) * float(smooth(x))
        if self.variant == "b":
            drift = -drift
        return base, par, drift

    # ------------------------------------------------------------ render ---
    def render(self, t):
        cam, cam_par, drift = self.camera(t)
        P = self.core
        # output pixel -> canvas position
        cx = (self.gx / self.os - P[0] - drift[0]) / cam + P[0]
        cy = (self.gy / self.os - P[1] - drift[1]) / cam + P[1]

        # liquid sway of the light: low-frequency flow field
        fx, fy = self._flow(t, cam, drift)
        plate = cv2.remap(self.plate, (cx + fx).astype(np.float32), (cy + fy).astype(np.float32),
                          cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT)

        rx, ry = cx - P[0], cy - P[1]
        u = rx * self.dir[0] + ry * self.dir[1]
        v = rx * self.nrm[0] + ry * self.nrm[1]
        if self.variant == "a":
            w = u + 0.28 * np.abs(v)
        else:
            w = np.sqrt(u * u + (2.2 * v) ** 2)
        vis = self.visibility(w, t)
        prof = np.exp(-(v / 210.0) ** 2)

        sign = 1.0 if self.variant == "a" else -1.0
        # energy rippling along the beam
        ripple = 0.5 + 0.5 * np.cos(2 * np.pi * (sign * u / 950.0 - t * 0.42))
        lit = plate * (1 + 0.09 * (prof * ripple))[..., None]

        # streaming filaments
        su = (sign * u)
        s1 = cv2.remap(self.streaks[0], np.mod(su - 420 * t, self.sw_).astype(np.float32),
                       (v + self.sh_ / 2).astype(np.float32), cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT)
        s2 = cv2.remap(self.streaks[1], np.mod(su * 0.8 - 700 * t + 1700, self.sw_).astype(np.float32),
                       (v * 1.1 + self.sh_ / 2).astype(np.float32), cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT)
        streak = (0.55 * s1 + 0.32 * s2)
        lit += plate * (streak * 0.3)[..., None]

        frame = lit * vis[..., None]

        # light fronts: a bright band in the beam's own colours
        frame += self._front_glow(plate, w, v, self.front_in(t), t, IN_START, IN_END)
        if t > OUT_START - 0.1:
            frame += self._front_glow(plate, w, v, self.front_out(t), t, OUT_START, OUT_END)

        # breathing core glow
        pulse = 0.035 + 0.03 * math.sin(2 * math.pi * t / 2.3)
        core_glow = np.exp(-((u / 520.0) ** 2 + (v / 170.0) ** 2))
        frame += (plate * (pulse * core_glow * vis)[..., None])

        if self.variant == "b":
            frame += self._core_flash(u, v, t)

        frame += self._particles(t, cam, drift, plate.shape)

        for s in self.sprites:
            self._draw_sprite(frame, s, t, cam_par, drift)

        # gentle highlight roll-off, then grain so gradients don't band
        frame = np.where(frame > 0.82, 0.82 + 0.18 * (1 - np.exp(-(frame - 0.82) / 0.18)), frame)
        rng = np.random.default_rng(int(t * 1000) + 5)
        frame += rng.normal(0, 0.004, frame.shape[:2]).astype(np.float32)[..., None]
        return np.clip(frame * 255 + 0.5, 0, 255).astype(np.uint8)

    def _flow(self, t, cam, drift):
        f = self.flow
        P = self.core
        cx = (self.cgx / self.os - P[0] - drift[0]) / cam + P[0]
        cy = (self.cgy / self.os - P[1] - drift[1]) / cam + P[1]
        fx = np.zeros_like(cx)
        fy = np.zeros_like(cy)
        for i in range(len(f["ang"])):
            kx = math.cos(f["ang"][i]) * 2 * math.pi / f["wl"][i]
            ky = math.sin(f["ang"][i]) * 2 * math.pi / f["wl"][i]
            s = f["amp"][i] * np.sin(kx * cx + ky * cy + f["spd"][i] * 2 * math.pi * t + f["ph"][i])
            fx += s * math.cos(f["dang"][i])
            fy += s * math.sin(f["dang"][i])
        size = (self.ow, self.oh)
        return (cv2.resize(fx, size, interpolation=cv2.INTER_CUBIC),
                cv2.resize(fy, size, interpolation=cv2.INTER_CUBIC))

    def _front_glow(self, plate, w, v, front, t, t0, t1):
        x = (t - t0) / (t1 - t0)
        if x <= -0.05 or x >= 1.08:
            return 0.0
        env = float(smooth(x / 0.12) * (1 - smooth((x - 0.82) / 0.26)))
        band = np.exp(-((w - front) / 150.0) ** 2)
        hot = np.exp(-((w - front) / 45.0) ** 2) * np.exp(-(v / 95.0) ** 2)
        glow = plate * (band * 1.25 * env)[..., None]
        glow += (hot * 0.55 * env)[..., None] * np.array([0.92, 1.0, 0.95], np.float32)
        return glow

    def _core_flash(self, u, v, t):
        """Variant b: burst at the start, implosion flash at the end."""
        a = math.exp(-((t - IN_START - 0.08) / 0.16) ** 2) * 0.75
        a += math.exp(-((t - (OUT_END - 0.25)) / 0.14) ** 2) * 1.3
        if a < 0.01:
            return 0.0
        r = np.exp(-((u / 300.0) ** 2 + (v / 70.0) ** 2))
        streak = np.exp(-((u / 1400.0) ** 2 + (v / 9.0) ** 2))
        g = (r * 0.9 + streak * 0.6) * a
        return g[..., None] * np.array([0.9, 1.0, 0.9], np.float32)

    def _particles(self, t, cam, drift, shape):
        p = self.parts
        sign = 1.0 if self.variant == "a" else -1.0
        span = 3000.0
        u = np.mod(p["u"] + sign * p["speed"] * t + 1500, span) - 1500
        v = p["v"] + p["sway"] * np.sin(2 * np.pi * p["sf"] * t + p["sp"])
        pts = self.core + u[:, None] * self.dir + v[:, None] * self.nrm
        vis = self.visibility(self.wave_coord(pts), t)
        tw = 0.55 + 0.45 * np.sin(2 * np.pi * p["tw"] * t + p["tp"])
        inten = p["bright"] * tw * vis * np.exp(-(v / 260.0) ** 2)
        ox = ((pts[:, 0] - self.core[0]) * cam + self.core[0] + drift[0]) * self.os
        oy = ((pts[:, 1] - self.core[1]) * cam + self.core[1] + drift[1]) * self.os
        small = np.zeros(shape[:2], np.float32)
        big = np.zeros(shape[:2], np.float32)
        h, w = shape[:2]
        for i in range(len(ox)):
            if inten[i] < 0.01 or not (1 <= ox[i] < w - 2 and 1 <= oy[i] < h - 2):
                continue
            x0, y0 = int(ox[i]), int(oy[i])
            fx, fy = ox[i] - x0, oy[i] - y0
            tgt = big if p["big"][i] else small
            tgt[y0, x0] += inten[i] * (1 - fx) * (1 - fy)
            tgt[y0, x0 + 1] += inten[i] * fx * (1 - fy)
            tgt[y0 + 1, x0] += inten[i] * (1 - fx) * fy
            tgt[y0 + 1, x0 + 1] += inten[i] * fx * fy
        layer = cv2.GaussianBlur(small, (0, 0), 1.3) * 9.0 + cv2.GaussianBlur(big, (0, 0), 3.2) * 40.0
        layer += cv2.GaussianBlur(small + big, (0, 0), 9.0) * 25.0
        # tint each speck with the light around it
        tint = cv2.GaussianBlur(cv2.resize(self.plate, (w // 8, h // 8)), (0, 0), 3)
        tint = cv2.resize(tint, (w, h))
        tint = tint / np.maximum(tint.max(2, keepdims=True), 0.05)
        return layer[..., None] * (0.55 * tint + 0.45)

    def _sprite_state(self, s, t):
        """Scale, rotation, offset and brightness of one shape at time t."""
        q_in = (t - s["t_on"]) / POP
        q_out = (t - s["t_off"]) / FADE
        if q_in <= 0 or q_out >= 1:
            return None
        anchored = bool(s["sides"])
        gain = neon_on(q_in, s["seed"]) if q_in < 1 else 1.0
        if anchored:
            scale = 0.55 + 0.45 * float(back_out(q_in, 1.4))
            rot = 0.0
        else:
            scale = 0.3 + 0.7 * float(back_out(q_in))
            rot = s["rot0"] * (1 - float(ease_out(q_in)))
        # idle float
        ft = t - s["t_on"]
        off = np.array([s["amp"] * math.sin(2 * math.pi * s["f1"] * ft + s["p1"]),
                        s["amp"] * math.sin(2 * math.pi * s["f2"] * ft + s["p2"])])
        if anchored:
            if "top" in s["sides"] or "bottom" in s["sides"]:
                off[1] = 0
            if "left" in s["sides"] or "right" in s["sides"]:
                off[0] = 0
        else:
            rot += 2.0 * math.sin(2 * math.pi * s["f2"] * ft + s["p1"])
        # glitch: a quick neon stutter mid-hold
        if s["glitch"] is not None and 0 <= t - s["glitch"] < 0.22:
            gain *= 0.15 if hash01(s["seed"], int((t - s["glitch"]) * 40)) < 0.5 else 1.0
        # switching off
        if q_out > 0:
            gain *= neon_on(1 - q_out, s["seed"] + 7, rate=20) if q_out < 1 else 0
            gain *= 1 - float(smooth((q_out - 0.4) / 0.6))
            if self.variant == "a":
                scale *= 1 + 0.22 * float(ease_out(q_out))
            else:
                scale *= 1 - 0.45 * float(ease_in_out(q_out))
                if not anchored:
                    rot += s["spin_out"] * float(ease_in_out(q_out))
        return scale, rot, off, gain

    def _draw_sprite(self, frame, s, t, cam_par, drift):
        st = self._sprite_state(s, t)
        if st is None:
            return
        scale, rot, off, gain = st
        if gain <= 0.005:
            return
        # crop px -> canvas: about the pivot, rotate+scale, then float offset
        a = math.radians(rot)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * scale
        piv = s["pivot"]
        # canvas -> output (parallax camera)
        C = np.eye(2) * cam_par * self.os
        c_t = ((-self.core * cam_par) + self.core + drift) * self.os
        A = C @ R
        b = C @ (piv - R @ piv + off) + c_t + A @ s["origin"]
        # corners of the crop in output space
        h, w = s["data"].shape[:2]
        corners = np.array([[0, 0], [w, 0], [0, h], [w, h]], np.float64) @ A.T + b
        x0 = max(int(math.floor(corners[:, 0].min())) - 1, 0)
        y0 = max(int(math.floor(corners[:, 1].min())) - 1, 0)
        x1 = min(int(math.ceil(corners[:, 0].max())) + 1, self.ow)
        y1 = min(int(math.ceil(corners[:, 1].max())) + 1, self.oh)
        if x1 <= x0 or y1 <= y0:
            return
        M = np.hstack([A, (b - np.array([x0, y0]))[:, None]]).astype(np.float32)
        warped = cv2.warpAffine(s["data"], M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        frame[y0:y1, x0:x1] += warped * gain


# ------------------------------------------------------------- pipeline ---
_SCENE = None


def _init(variant, fmt):
    global _SCENE
    cv2.setNumThreads(1)
    _SCENE = Scene(variant, fmt)


def _frame(i):
    return _SCENE.render(i / FPS).tobytes()


def render_video(variant, fmt, workers):
    os.makedirs(OUTPUT, exist_ok=True)
    w, h = FORMATS[fmt]["out"]
    path = os.path.join(OUTPUT, f"fasel_{variant}_{fmt}.mp4")
    n = int(round(DURATION * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-x264-params", "aq-mode=3",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.Pool(workers, initializer=_init, initargs=(variant, fmt)) as pool:
        for k, buf in enumerate(pool.imap(_frame, range(n), chunksize=2)):
            enc.stdin.write(buf)
            if k % 30 == 0:
                print(f"  {variant} {fmt}: frame {k}/{n}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["a", "b"], nargs="*", default=["a", "b"])
    ap.add_argument("--format", choices=list(FORMATS), nargs="*", default=list(FORMATS))
    ap.add_argument("--stills", help="comma-separated times: write preview PNGs instead")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    for v in args.variant:
        for f in args.format:
            if args.stills:
                sc = Scene(v, f)
                os.makedirs(os.path.join(BUILD, "stills"), exist_ok=True)
                for ts in args.stills.split(","):
                    p = os.path.join(BUILD, "stills", f"{v}_{f}_{float(ts):05.2f}.png")
                    cv2.imwrite(p, sc.render(float(ts)))
                    print("wrote", p)
            else:
                render_video(v, f, args.workers)


if __name__ == "__main__":
    main()
