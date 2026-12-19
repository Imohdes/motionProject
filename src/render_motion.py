"""One-minute main-screen motion, no reveal: the scene is alive from the first frame.

Everything moves, all the time:
  the light   the beam sways and breathes, its white-hot core glides along it,
              soft pulses of light travel down its length, a second, softer
              layer of glow drifts the other way, and specks of light stream
              along it
  the shapes  drift in a slow, wide current (neighbours move together, so the
              clusters stay composed), each one also sways, turns and breathes;
              a soft wave of glow runs through the neon
  the screen  the camera floats in a slow push and pan
Every motion repeats exactly once a minute, so the clip also loops seamlessly.

Output: output/motion_<v>_60s.mp4  (6656 x 2304, 30 fps)
        output/motion_<v>_preview.mp4  (small copy for phones)

Run:  python3 src/render_motion.py --variant b
      python3 src/render_motion.py --stills=0,15,30   # preview PNGs
"""
import argparse
import math
import multiprocessing as mp
import os
import subprocess

import cv2
import numpy as np

from render import BUILD, OUTPUT
from render_screen import FPS, OUT_H, OUT_W, TAU, WORK_H, WORK_W, ScreenScene

DURATION = 60.0

# per-design look of the moving light (defaults are the class attributes).
# The stage design already has a soft, logo-friendly centre: the motion keeps
# it that way (no white streak, gentler pulses, colours left exactly as drawn).
LOOK = {
    "c": dict(flare_dim=0.0, streak_amp=0.0, pulse_amp=0.12, breath_amp=0.5, swell_amp=0.08,
              light_cap=(74.0, 82.0), edge_keep=True),
    # design 1's shapes, with exactly design 1's motion, on the stage background
    "d": dict(flare_dim=0.0, streak_amp=0.0, pulse_amp=0.12, breath_amp=0.5, swell_amp=0.08,
              light_cap=(74.0, 82.0), motion_of="a", light_of="c"),
}


class MotionScene(ScreenScene):
    loop = DURATION
    swell_amp, swell_cyc, breath_cyc = 0.10, 4, 6

    streak_amp, pulse_amp, breath_amp = 1.0, 0.2, 1.0
    light_cap = None      # (knee, cap) in Lab lightness: keep the moving light this bright at most
    edge_keep = False     # keep shapes that sit close to an edge from leaving the screen

    def __init__(self, variant):
        for key, value in LOOK.get(variant, {}).items():
            setattr(self, key, value)
        super().__init__(variant)
        rng = np.random.default_rng({"a": 101, "b": 202}.get(getattr(self, "motion_of", variant), 303))
        centers = np.array([s["center"] for s in self.sprites])
        for i, s in enumerate(self.sprites):
            dist = np.linalg.norm(centers - s["center"], axis=1)
            dist[i] = np.inf
            size = float(max(s["data"].shape[:2])) / s["res"]
            s.update(
                wob=float(np.clip(0.16 * dist.min(), 3.0, 9.0)),
                kwx=int(rng.integers(3, 7)), kwy=int(rng.integers(3, 7)),
                px=float(rng.uniform(0, TAU)), py=float(rng.uniform(0, TAU)),
                rot_amp=float(rng.uniform(5, 11)), kr=int(rng.integers(2, 5)),
                pr=float(rng.uniform(0, TAU)),
                scl_amp=float(rng.uniform(0.02, 0.045)), ks=int(rng.integers(2, 5)),
                ps=float(rng.uniform(0, TAU)),
                depth=float(np.clip(size / 260.0, 0.75, 1.25)),  # bigger = nearer
            )
        k = 4
        self.current = dict(
            ang=rng.uniform(0, TAU, k), wl=rng.uniform(550, 1100, k),
            amp=rng.uniform(10, 17, k), cyc=rng.integers(2, 5, k),
            ph=rng.uniform(0, TAU, k), dang=rng.uniform(0, TAU, k),
        )
        self.cam = dict(pz=float(rng.uniform(0, TAU)), px=float(rng.uniform(0, TAU)),
                        py=float(rng.uniform(0, TAU)))
        self.light = dict(sway=float(rng.uniform(0, TAU)), slide=float(rng.uniform(0, TAU)),
                          width=float(rng.uniform(0, TAU)), flare=float(rng.uniform(0, TAU)),
                          pulse=rng.uniform(0, 1, 2), drift=rng.uniform(0, TAU, 4))
        # a quarter-size copy of the light for the soft drifting glow layer
        self.q = 4
        self.plate_q = cv2.resize(self.plate, (self.plate.shape[1] // self.q, self.plate.shape[0] // self.q),
                                  interpolation=cv2.INTER_AREA)
        lx = (np.arange(WORK_W // self.q, dtype=np.float32) + 0.5) * self.q / self.k
        ly = (np.arange(WORK_H // self.q, dtype=np.float32) + 0.5) * self.q / self.k
        self.lgx, self.lgy = np.meshgrid(lx, ly)
        if self.edge_keep:
            self._build_edge_groups(rng)
        light_of = getattr(self, "light_of", None)
        if light_of:
            # the background, its light and the camera move exactly as in
            # another design's video (the shapes keep their own motion)
            src = MotionScene(light_of)
            for key in ("plate", "plate_q", "core", "dir", "nrm", "sign", "flow", "specks",
                        "cam", "light", "tint"):
                setattr(self, key, getattr(src, key))

    def _build_flow(self, rng):
        k = 7
        self.flow = dict(
            ang=rng.uniform(0, TAU, k), wl=rng.uniform(450, 1400, k),
            amp=rng.uniform(7, 14, k), cyc=rng.integers(2, 6, k),
            ph=rng.uniform(0, TAU, k), dang=rng.uniform(0, TAU, k),
        )

    def camera(self, t, r=None):
        """Slow float: push between 1.0x and 1.06x and pan, never past the edges."""
        ph = TAU * t / self.loop
        c = self.cam
        z = 1.03 + 0.03 * math.sin(ph + c["pz"])
        room_x = min(self.core[0], self.cw - self.core[0]) * (z - 1) * 0.9
        room_y = min(self.core[1], self.ch - self.core[1]) * (z - 1) * 0.9
        drift = np.array([room_x * math.sin(ph + c["px"]),
                          room_y * math.sin(2 * ph + c["py"])], np.float32)
        z_par = 1 + (z - 1) * 1.4          # shapes sit nearer the lens
        return z, z_par, drift

    def _current_at(self, p, t):
        f = self.current
        out = np.zeros(2)
        for i in range(len(f["ang"])):
            kx = math.cos(f["ang"][i]) * TAU / f["wl"][i]
            ky = math.sin(f["ang"][i]) * TAU / f["wl"][i]
            v = f["amp"][i] * math.sin(kx * p[0] + ky * p[1]
                                       - TAU * f["cyc"][i] * t / self.loop + f["ph"][i])
            out += v * np.array([math.cos(f["dang"][i]), math.sin(f["dang"][i])])
        return out

    def _draw_sprite(self, frame, s, t, r, zoom_par, drift):
        if s["hidden"]:
            return
        if self.edge_keep:
            return self._draw_sprite_edge(frame, s, t, zoom_par, drift)
        ph = TAU * t / self.loop
        off = self._current_at(s["center"], t) * s["depth"]
        off += np.array([s["wob"] * math.sin(s["kwx"] * ph + s["px"]),
                         s["wob"] * math.sin(s["kwy"] * ph + s["py"])])
        anchored = bool(s["sides"])
        rot = 0.0 if anchored else s["rot_amp"] * math.sin(s["kr"] * ph + s["pr"])
        if anchored:
            # shapes cut by the screen edge slide along it, never away from it
            if "top" in s["sides"] or "bottom" in s["sides"]:
                off[1] = 0
            if "left" in s["sides"] or "right" in s["sides"]:
                off[0] = 0
            # pin them to the screen edge: the camera's push and pan must not
            # carry them off screen (or pull their cut edge into view)
            p_out = (s["pivot"] + off - self.core) * zoom_par + self.core + drift
            if "left" in s["sides"]:
                off[0] += (0 - p_out[0]) / zoom_par
            if "right" in s["sides"]:
                off[0] += (self.cw - p_out[0]) / zoom_par
            if "top" in s["sides"]:
                off[1] += (0 - p_out[1]) / zoom_par
            if "bottom" in s["sides"]:
                off[1] += (self.ch - p_out[1]) / zoom_par
        scale = 1 + s["scl_amp"] * math.sin(s["ks"] * ph + s["ps"])
        along = float((s["center"] - self.core) @ self.dir)
        gain = 1 + 0.10 * math.sin(3 * ph - self.sign * along / 260.0 + s["pg"])
        self._blit(frame, s, scale, rot, off, gain, 0.0, zoom_par, drift)

    # ---------------------------------------- shapes that live at the edges ---
    edge_motion = 1.5     # how far the shapes travel (x the drift of designs 1 and 2)
    edge_margin = 15.0    # canvas units kept between a shape and the screen edge

    def _build_edge_groups(self, rng):
        """Shapes that sit close together move as one group, so they never collide.

        Each group drifts along the free directions (a group with a shape cut
        by the left or right edge only glides up and down, and so on); a shape
        cut by an edge also slides part-way out of the screen and back, free
        shapes turn, and every shape breathes in size and glow.
        """
        n = len(self.sprites)
        parent = list(range(n))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for i in range(n):
            for j in range(i + 1, n):
                a, b = self.sprites[i]["core_box"], self.sprites[j]["core_box"]
                if max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3]) < 85:
                    parent[find(i)] = find(j)
        for root in sorted({find(i) for i in range(n)}):
            members = [i for i in range(n) if find(i) == root]
            boxes = np.array([self.sprites[i]["core_box"] for i in members])
            box = np.concatenate([boxes[:, :2].min(0), boxes[:, 2:].max(0)])
            sides = set().union(*[self.sprites[i]["sides"] for i in members])
            room = np.array([min(box[0], self.cw - box[2]), min(box[1], self.ch - box[3])])
            grp = dict(
                box=box, center=(box[:2] + box[2:]) / 2,
                free=np.array([not ({"left", "right"} & sides), not ({"top", "bottom"} & sides)]),
                g=np.clip((room - 20.0) / 200.0, 0.0, 1.0),   # how much the camera carries it
                depth=float(np.mean([self.sprites[i]["depth"] for i in members])),
                wob=float(rng.uniform(14, 22)), kwx=int(rng.integers(2, 5)), kwy=int(rng.integers(2, 5)),
                px=float(rng.uniform(0, TAU)), py=float(rng.uniform(0, TAU)),
            )
            for i in members:
                self.sprites[i]["edge_group"] = grp
                self.sprites[i]["alone"] = len(members) == 1

    def _soft_room(self, d, lo, hi):
        """Ease a displacement d into the room [-lo, hi] (no hard stops)."""
        if d >= 0:
            return hi * math.tanh(d / hi) if hi > 1e-3 else 0.0
        return -lo * math.tanh(-d / lo) if lo > 1e-3 else 0.0

    def _draw_sprite_edge(self, frame, s, t, zoom_par, drift):
        ph = TAU * t / self.loop
        grp = s["edge_group"]
        m = self.edge_motion
        own = self._current_at(grp["center"], t) * grp["depth"] * m
        own += np.array([grp["wob"] * math.sin(grp["kwx"] * ph + grp["px"]),
                         grp["wob"] * math.sin(grp["kwy"] * ph + grp["py"])])
        # the camera carries shapes less the nearer they sit to an edge
        piv = s["pivot"]
        cam = ((piv + own - self.core) * zoom_par + self.core + drift) - (piv + own)
        total = own + grp["g"] * cam
        # free to roam inward; toward the nearest edge only as far as keeps the
        # group's middle on screen
        c, mg = grp["center"], self.edge_margin
        for ax, size in ((0, self.cw), (1, self.ch)):
            if grp["free"][ax]:
                total[ax] = self._soft_room(total[ax], max(c[ax] - mg, 0.0), max(size - c[ax] - mg, 0.0))
            else:
                total[ax] = 0.0
        # a shape cut by an edge slides part-way out through it and back in
        cb = s["core_box"]
        out = 0.5 - 0.5 * math.cos(s["kr"] * ph + s["pr"])
        for side, ax, sign in (("left", 0, -1), ("right", 0, 1), ("top", 1, -1), ("bottom", 1, 1)):
            if side in s["sides"]:
                total[ax] += sign * 0.3 * (cb[ax + 2] - cb[ax]) * out
        if s["sides"]:
            rot = 0.0
        else:
            rot = s["rot_amp"] * (1.3 if s["alone"] else 0.8) * math.sin(s["kr"] * ph + s["pr"])
        scale = 1 + 1.5 * s["scl_amp"] * math.sin(s["ks"] * ph + s["ps"])
        # where the shape should be on screen -> its offset before the camera
        p_out = piv + total
        off = (p_out - self.core - drift) / zoom_par + self.core - piv
        along = float((s["center"] - self.core) @ self.dir)
        gain = 1 + 0.15 * math.sin(3 * ph - self.sign * along / 260.0 + s["pg"])
        self._blit(frame, s, scale, rot, off, gain, 0.0, zoom_par, drift)

    # ------------------------------------------------------------ light ---
    def _build_specks(self, rng):
        """Specks of light that stream along the beam and twinkle."""
        n = 170
        self.specks = dict(
            u0=rng.uniform(-1700, 1700, n), v0=rng.normal(0, 190, n), m=rng.integers(1, 3, n),
            sway=rng.uniform(5, 25, n), ks=rng.integers(2, 6, n), ps=rng.uniform(0, TAU, n),
            tw=rng.integers(8, 20, n), pt=rng.uniform(0, TAU, n),
            bright=rng.uniform(0.3, 1.0, n), big=rng.random(n) < 0.2,
        )

    def _specks(self, t, r, zoom, drift):
        sp = self.specks
        ph = TAU * t / self.loop
        span = 3400.0
        u = np.mod(sp["u0"] + self.sign * sp["m"] * span * t / self.loop + span / 2, span) - span / 2
        v = sp["v0"] + sp["sway"] * np.sin(sp["ks"] * ph + sp["ps"])
        a = (sp["bright"] * (0.55 + 0.45 * np.sin(sp["tw"] * ph + sp["pt"]))
             * np.exp(-(v / 300.0) ** 2) * np.clip((span / 2 - np.abs(u)) / 300.0, 0, 1))
        P = self.core
        X = ((u * self.dir[0] + v * self.nrm[0]) * zoom + P[0] + drift[0]) * self.k
        Y = ((u * self.dir[1] + v * self.nrm[1]) * zoom + P[1] + drift[1]) * self.k
        small = np.zeros((WORK_H, WORK_W), np.float32)
        big = np.zeros((WORK_H, WORK_W), np.float32)
        ok = (a > 0.01) & (X >= 1) & (X < WORK_W - 2) & (Y >= 1) & (Y < WORK_H - 2)
        for i in np.nonzero(ok)[0]:
            x0, y0 = int(X[i]), int(Y[i])
            ax, ay = X[i] - x0, Y[i] - y0
            tgt = big if sp["big"][i] else small
            tgt[y0, x0] += a[i] * (1 - ax) * (1 - ay)
            tgt[y0, x0 + 1] += a[i] * ax * (1 - ay)
            tgt[y0 + 1, x0] += a[i] * (1 - ax) * ay
            tgt[y0 + 1, x0 + 1] += a[i] * ax * ay
        glow = (cv2.GaussianBlur(small, (0, 0), 1.6) * 7.0
                + cv2.GaussianBlur(big, (0, 0), 4.5) * 30.0
                + cv2.GaussianBlur(small + big, (0, 0), 12.0) * 22.0)
        tint = cv2.resize(self.tint, (WORK_W, WORK_H), interpolation=cv2.INTER_LINEAR)
        return glow[..., None] * (0.5 * tint + 0.5) * 0.55

    def _light_coords(self, cx, cy, t, sway_deg, slide_amp, scale=1.0):
        """Where to sample the light so the beam sways, breathes and its core glides."""
        L = self.light
        ph = TAU * t / self.loop
        P = self.core
        rx, ry = cx - P[0], cy - P[1]
        u = rx * self.dir[0] + ry * self.dir[1]
        v = rx * self.nrm[0] + ry * self.nrm[1]
        th = math.radians(sway_deg) * math.sin(2 * ph + L["sway"])
        slide = slide_amp * math.sin(3 * ph + L["slide"])
        width = 1 + 0.08 * math.sin(4 * ph + L["width"])
        us = (u - slide * np.exp(-(u / 950.0) ** 2)) / scale
        vs = v / (width * scale)
        ur = us * math.cos(th) + vs * math.sin(th)
        vr = -us * math.sin(th) + vs * math.cos(th)
        sx = P[0] + ur * self.dir[0] + vr * self.nrm[0]
        sy = P[1] + ur * self.dir[1] + vr * self.nrm[1]
        return sx, sy, u, v, slide

    # how much the white flare is softened (room for white logos on top)
    flare_dim, flare_tint = 0.48, 1.15

    def _soften_flare(self, frame):
        """Calm the white-hot flare so white logos read on top of it.

        A broad, soft region around the near-white glow (no edges: it is a
        wide blur of where the light is white) gets its lightness compressed
        above mid-grey, so the glow keeps its shape and motion, only lower.
        The white is tinted with the beam's own colour around it, so the core
        reads as soft luminous green-lime light rather than grey.
        Saturated colour far from the core (orange, yellow, blue) is untouched.
        """
        lab = cv2.cvtColor(np.clip(frame, 0, 1.5), cv2.COLOR_BGR2Lab)
        q = 8
        ls = cv2.resize(lab, (WORK_W // q, WORK_H // q), interpolation=cv2.INTER_AREA)
        Ls, cs = ls[..., 0], np.hypot(ls[..., 1], ls[..., 2])
        hot = np.clip((Ls - 75.0) / 20.0, 0, 1) * np.clip(1 - cs / 60.0, 0, 1)
        region = 1 - np.exp(-cv2.GaussianBlur(hot, (0, 0), 16) / 0.22)
        # the colour of the light around the white, to tint it with
        wc = np.clip(cs / 45.0, 0, 1) * np.clip((Ls - 45.0) / 30.0, 0, 1)
        den = cv2.GaussianBlur(wc, (0, 0), 16) + 1e-4
        a_loc = cv2.GaussianBlur(ls[..., 1] * wc, (0, 0), 16) / den
        b_loc = cv2.GaussianBlur(ls[..., 2] * wc, (0, 0), 16) / den
        up = lambda m: cv2.resize(m, (WORK_W, WORK_H), interpolation=cv2.INTER_CUBIC)
        w, a_loc, b_loc = up(region), up(a_loc), up(b_loc)

        Lc, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
        lab[..., 0] = Lc - w * self.flare_dim * np.maximum(Lc - 50.0, 0)
        neutral = w * np.clip(1 - np.hypot(a, b) / 60.0, 0, 1)
        lab[..., 1] = a + neutral * (self.flare_tint * a_loc - a)
        lab[..., 2] = b + neutral * (self.flare_tint * b_loc - b)
        return np.maximum(cv2.cvtColor(lab, cv2.COLOR_Lab2BGR), 0)

    def _cap_light(self, frame):
        """Roll the light's lightness off smoothly above a knee, hue untouched."""
        knee, cap = self.light_cap
        lab = cv2.cvtColor(np.clip(frame, 0, 1.5), cv2.COLOR_BGR2Lab)
        L = lab[..., 0]
        s = cap - knee
        lab[..., 0] = np.where(L > knee, knee + s * (1 - np.exp(-(L - knee) / s)), L)
        return np.maximum(cv2.cvtColor(lab, cv2.COLOR_Lab2BGR), 0)

    def render(self, t, r=None):
        ph = TAU * t / self.loop
        L = self.light
        zoom, zoom_par, drift = self.camera(t)
        P = self.core
        cx = (self.gx - P[0] - drift[0]) / zoom + P[0]
        cy = (self.gy - P[1] - drift[1]) / zoom + P[1]
        fx, fy = self._flow(t, zoom, drift)
        sx, sy, u, v, slide = self._light_coords(cx, cy, t, 2.6, 240.0)
        plate = cv2.remap(self.plate, (sx + fx).astype(np.float32), (sy + fy).astype(np.float32),
                          cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        # a second, softer layer of the same light drifting the other way
        lcx = (self.lgx - P[0] - drift[0]) / zoom + P[0]
        lcy = (self.lgy - P[1] - drift[1]) / zoom + P[1]
        d = L["drift"]
        lsx, lsy, _, _, _ = self._light_coords(lcx, lcy, t + self.loop / 2, -3.2, -300.0, scale=1.12)
        lsx = lsx + 40 * np.sin(lcy / 300.0 + 2 * ph + d[0]) + 25 * math.sin(3 * ph + d[1])
        lsy = lsy + 25 * np.sin(lcx / 420.0 - 3 * ph + d[2]) + 12 * math.sin(2 * ph + d[3])
        soft = cv2.remap(self.plate_q, (lsx / self.q).astype(np.float32), (lsy / self.q).astype(np.float32),
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        soft = cv2.GaussianBlur(soft, (0, 0), 5)
        soft = cv2.resize(soft, (WORK_W, WORK_H), interpolation=cv2.INTER_CUBIC)
        light = plate * 0.7 + soft * 0.33

        prof = np.exp(-(v / 240.0) ** 2)
        swell = 0.5 + 0.5 * np.cos(TAU * (self.sign * u / 1700.0 - self.swell_cyc * t / self.loop))
        # pulses of light travelling down the beam, from its orange end
        pulses = np.zeros_like(u)
        for k, cyc in enumerate((5, 4)):
            pos = -1800 + 3600 * ((cyc * t / self.loop + L["pulse"][k]) % 1.0)
            pulses += np.exp(-((self.sign * u - pos) / 380.0) ** 2)
        pulses *= np.exp(-(v / 220.0) ** 2)
        # the white-hot core glides with the beam and breathes
        cu = u - slide
        core = np.exp(-((cu / 620.0) ** 2 + (v / 180.0) ** 2))
        breath = (0.03 + 0.03 * math.sin(5 * ph + L["flare"])) * self.breath_amp
        frame = light * (1 + self.swell_amp * prof * swell + self.pulse_amp * pulses
                         + breath * core)[..., None]
        if self.streak_amp > 0:
            streak = np.exp(-((cu / 900.0) ** 2 + (v / 34.0) ** 2))
            frame += (streak * (0.05 + 0.04 * math.sin(5 * ph + L["flare"])) * self.streak_amp)[
                ..., None] * np.array([0.95, 1.0, 0.92], np.float32)
        if self.flare_dim > 0:
            frame = self._soften_flare(frame)
        if self.light_cap:
            frame = self._cap_light(frame)

        frame += self._specks(t, r, zoom, drift)
        for s in self.sprites:
            self._draw_sprite(frame, s, t, r, zoom_par, drift)

        frame = np.where(frame > 0.86, 0.86 + 0.14 * (1 - np.exp(-(frame - 0.86) / 0.14)), frame)
        big = cv2.resize(frame, (OUT_W, OUT_H), interpolation=cv2.INTER_CUBIC)
        i = int(round((t + 100) * FPS))
        oy, ox = (i * 37) % 64, (i * 53) % 64
        big += (self.noise[oy:oy + OUT_H, ox:ox + OUT_W] * 0.003)[..., None]
        return np.clip(big * 255 + 0.5, 0, 255).astype(np.uint8)

# ------------------------------------------------------------- pipeline ---
_SCENE = None


def _init(variant):
    global _SCENE
    cv2.setNumThreads(1)
    _SCENE = MotionScene(variant)


def _frame(i):
    return _SCENE.render(i / FPS).tobytes()


def encode(variant, workers, preset="medium"):
    os.makedirs(OUTPUT, exist_ok=True)
    path = os.path.join(OUTPUT, f"motion_{variant}_60s.mp4")
    n = int(round(DURATION * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", preset, "-crf", "19", "-x264-params", "aq-mode=3",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.Pool(workers, initializer=_init, initargs=(variant,)) as pool:
        for k, buf in enumerate(pool.imap(_frame, range(n))):
            enc.stdin.write(buf)
            if k % 150 == 0:
                print(f"  {variant}: frame {k}/{n}", flush=True)
    enc.stdin.close()
    enc.wait()
    preview = os.path.join(OUTPUT, f"motion_{variant}_preview.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path,
                    "-vf", "scale=1920:-2:flags=area,format=yuv420p",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-movflags", "+faststart",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    preview], check=True)
    print("wrote", path, "and", preview, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["a", "b", "c", "d"], nargs="*", default=["b", "a"])
    ap.add_argument("--stills", help="comma-separated times in seconds: preview PNGs only")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--preset", default="medium", help="x264 preset (faster = quicker encode)")
    args = ap.parse_args()
    for v in args.variant:
        if args.stills:
            sc = MotionScene(v)
            os.makedirs(os.path.join(BUILD, "stills"), exist_ok=True)
            for ts in args.stills.split(","):
                p = os.path.join(BUILD, "stills", f"motion_{v}_{float(ts):05.1f}.png")
                cv2.imwrite(p, sc.render(float(ts)))
                print("wrote", p)
        else:
            encode(v, args.workers, args.preset)


if __name__ == "__main__":
    main()
