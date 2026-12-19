"""Main-screen version: a calm reveal, then continuous gentle motion that loops.

Output per design (6656 x 2304):
  screen_<v>_reveal.mp4  the design builds up softly from black (blur-to-focus,
                         slow settle, shapes ease in one after another)
  screen_<v>_loop.mp4    continuous, slow motion: the light flows, the shapes
                         float; the last frame runs straight into the first,
                         so it repeats with no visible seam
The reveal's last frame runs straight into the loop's first frame, so play
the reveal once and then the loop on repeat.

Run:  python3 src/render_screen.py                 # both designs
      python3 src/render_screen.py --variant a
      python3 src/render_screen.py --stills -4,-1,0,7  # preview PNGs (t < 0 = reveal)
"""
import argparse
import math
import multiprocessing as mp
import os
import subprocess

import cv2
import numpy as np

from render import BUILD, OUTPUT, clamp01, ease_in_out, ease_out, hash01, smooth

OUT_W, OUT_H = 6656, 2304
WORK_W, WORK_H = OUT_W // 2, OUT_H // 2   # composited here, then upscaled 2x
FPS = 30
REVEAL = 6.0    # seconds
LOOP = 20.0     # seconds; every motion in the loop repeats exactly in this time
TAU = 2 * math.pi


def ease_out_soft(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 4


class ScreenScene:
    loop = LOOP          # every motion repeats exactly in this many seconds
    swell_amp, swell_cyc, breath_cyc = 0.07, 1, 2

    def __init__(self, variant):
        self.variant = variant
        d = np.load(os.path.join(BUILD, f"layers_{variant}.npz"))
        # +1 when the orange end of the light is on the left
        self.sign = float(d["sign"]) if "sign" in d.files else (1.0 if variant == "a" else -1.0)
        plate = d["plate"]
        sh, sw = plate.shape[:2]
        # canvas keeps the source height; it is wider than the source design,
        # so the light is extended at both sides and the shape groups move out
        # to the left and right edges
        # the screen is wider than the design: the soft light is stretched
        # sideways to fill it, the shapes keep their own proportions
        self.ch = float(sh)
        self.cw = sh * OUT_W / OUT_H
        self.k = WORK_H / self.ch                      # work px per canvas unit
        self.sx = self.cw / sw
        self.plate = cv2.resize(plate, (int(math.ceil(self.cw)), sh), interpolation=cv2.INTER_CUBIC)
        d_src = d["beam_dir"].astype(np.float32)
        self.dir = np.array([d_src[0] * self.sx, d_src[1]], np.float32)
        self.dir /= np.linalg.norm(self.dir)
        self.nrm = np.array([-self.dir[1], self.dir[0]], np.float32)
        self.core = d["beam_core"].astype(np.float32) * np.array([self.sx, 1], np.float32)

        seed = getattr(self, "motion_of", variant)       # whose motion the shapes follow
        rng = np.random.default_rng(21 if seed == "a" else 33)
        self.sprites = []
        for i in range(int(d["n_sprites"])):
            data = d[f"s{i}_data"].astype(np.float32)
            origin = d[f"s{i}_origin"].astype(np.float64)
            center = d[f"s{i}_center"].astype(np.float64)
            res = float(d[f"s{i}_res"]) if f"s{i}_res" in d.files else 1.0  # data px per unit
            sides = self._anchored_sides(data, origin, sw, sh, res)
            if f"s{i}_whole" in d.files:
                sides = []                 # the whole shape is there: nothing is cut
            if "left" in sides:
                dx = 0.0
            elif "right" in sides:
                dx = self.cw - sw
            else:
                dx = center[0] * (self.sx - 1)
            origin[0] += dx
            center[0] += dx
            core_box = d[f"s{i}_core_box"].astype(np.float64) + np.array([dx, 0, dx, 0])
            pivot = center.copy()
            if "top" in sides:
                pivot[1] = 0
            if "bottom" in sides:
                pivot[1] = self.ch
            if "left" in sides:
                pivot[0] = 0
            if "right" in sides:
                pivot[0] = self.cw
            to_core = self.core - center
            to_core /= max(np.linalg.norm(to_core), 1e-6)
            self.sprites.append(dict(
                data=data, res=res, origin=origin, center=center, pivot=pivot, sides=sides,
                core_box=core_box,
                hidden=bool(d[f"s{i}_hidden"]) if f"s{i}_hidden" in d.files else False,
                to_core=to_core,
                rot0=float(rng.uniform(4, 8) * rng.choice([-1, 1])),
                kx=int(rng.integers(1, 3)), ky=int(rng.integers(1, 3)), kr=int(rng.integers(1, 3)),
                px=float(rng.uniform(0, TAU)), py=float(rng.uniform(0, TAU)),
                pr=float(rng.uniform(0, TAU)), pg=float(rng.uniform(0, TAU)),
                amp=float(rng.uniform(2.0, 3.5)), rot_amp=float(rng.uniform(1.0, 2.2)),
                group=1 if center[0] > self.cw / 2 else 0,
            ))
        # each corner cluster drifts as one, gently out toward its corner and
        # back (never inward, so shapes cut by the screen edge stay cut there)
        self.groups = []
        for g in (0, 1):
            ys = [s["center"][1] for s in self.sprites if s["group"] == g]
            self.groups.append(dict(
                sx=1.0 if g == 1 else -1.0,
                sy=-1.0 if (np.mean(ys) if ys else 0) < self.ch / 2 else 1.0,
                ph=float(rng.uniform(0, TAU)),
            ))
        # shapes ease in one after another, nearest to the light first
        order = np.argsort([np.linalg.norm(s["center"] - self.core) for s in self.sprites])
        n = len(order)
        for rank, i in enumerate(order):
            self.sprites[i]["start"] = 0.36 + 0.32 * rank / max(n - 1, 1) + rng.uniform(0, 0.03)
            self.sprites[i]["dur"] = 0.27

        self._build_flow(rng)
        self._build_specks(rng)

        xs = (np.arange(WORK_W, dtype=np.float32) + 0.5) / self.k
        ys = (np.arange(WORK_H, dtype=np.float32) + 0.5) / self.k
        self.gx, self.gy = np.meshgrid(xs, ys)
        cxs = np.linspace(0, WORK_W, 121, dtype=np.float32) / self.k
        cys = np.linspace(0, WORK_H, 43, dtype=np.float32) / self.k
        self.cgx, self.cgy = np.meshgrid(cxs, cys)
        # tint for the dust specks
        tint = cv2.resize(self.plate, (int(self.cw) // 8, int(self.ch) // 8), interpolation=cv2.INTER_AREA)
        tint = cv2.GaussianBlur(tint, (0, 0), 2)
        self.tint = tint / np.maximum(tint.max(2, keepdims=True), 0.05)
        self.noise = np.random.default_rng(3).normal(0, 1, (OUT_H + 64, OUT_W + 64)).astype(np.float32)

    # ------------------------------------------------------------ setup ---
    @staticmethod
    def _anchored_sides(data, origin, sw, sh, res=1.0):
        x0, y0 = origin
        h, w = data.shape[0] / res, data.shape[1] / res
        mag = np.abs(data).max(2)
        sides = []
        if y0 <= 0.5 and mag[0].max() > 0.04:
            sides.append("top")
        if y0 + h >= sh - 0.5 and mag[-1].max() > 0.04:
            sides.append("bottom")
        if x0 <= 0.5 and mag[:, 0].max() > 0.04:
            sides.append("left")
        if x0 + w >= sw - 0.5 and mag[:, -1].max() > 0.04:
            sides.append("right")
        return sides

    def _build_flow(self, rng):
        k = 7
        self.flow = dict(
            ang=rng.uniform(0, TAU, k), wl=rng.uniform(450, 1400, k),
            amp=rng.uniform(5, 11, k), cyc=rng.integers(1, 3, k),  # cycles per loop
            ph=rng.uniform(0, TAU, k), dang=rng.uniform(0, TAU, k),
        )

    def _build_specks(self, rng):
        n = 70
        self.specks = dict(
            cyc=rng.integers(2, 5, n), ph=rng.uniform(0, 1, n),
            bright=rng.uniform(0.35, 1.0, n), big=rng.random(n) < 0.25,
        )

    # ------------------------------------------------------------ motion ---
    def camera(self, t, r):
        """Slow breathing push and drift; during the reveal a soft settle."""
        b = (1 - math.cos(TAU * t / self.loop)) / 2
        zoom = 1.0 + 0.012 * b
        zoom_par = 1.0 + 0.022 * b                # shapes sit nearer the lens
        drift = np.array([10.0 * math.sin(TAU * t / self.loop) * self.sign,
                          4.0 * math.sin(2 * TAU * t / self.loop)], np.float32)
        if r is not None:
            settle = 1 - float(ease_out_soft(r))
            zoom *= 1 + 0.06 * settle
            zoom_par *= 1 + 0.09 * settle
        return zoom, zoom_par, drift

    def reveal_light(self, w, r):
        """How much of the light is up at distance w from the core (reveal only)."""
        front = 300 + 2700 * float(smooth(r / 0.85))
        return smooth((front - w) / 1100.0) * float(ease_in_out(r / 0.3))

    def _flow(self, t, zoom, drift):
        f = self.flow
        P = self.core
        cx = (self.cgx - P[0] - drift[0]) / zoom + P[0]
        cy = (self.cgy - P[1] - drift[1]) / zoom + P[1]
        fx = np.zeros_like(cx)
        fy = np.zeros_like(cy)
        for i in range(len(f["ang"])):
            kx = math.cos(f["ang"][i]) * TAU / f["wl"][i]
            ky = math.sin(f["ang"][i]) * TAU / f["wl"][i]
            s = f["amp"][i] * np.sin(kx * cx + ky * cy - TAU * f["cyc"][i] * t / self.loop + f["ph"][i])
            fx += s * math.cos(f["dang"][i])
            fy += s * math.sin(f["dang"][i])
        return (cv2.resize(fx, (WORK_W, WORK_H), interpolation=cv2.INTER_CUBIC),
                cv2.resize(fy, (WORK_W, WORK_H), interpolation=cv2.INTER_CUBIC))

    # ------------------------------------------------------------ render ---
    def render(self, t, r=None):
        """t: loop time (may be negative during the reveal); r: reveal progress 0..1."""
        zoom, zoom_par, drift = self.camera(t, r)
        P = self.core
        cx = (self.gx - P[0] - drift[0]) / zoom + P[0]
        cy = (self.gy - P[1] - drift[1]) / zoom + P[1]
        fx, fy = self._flow(t, zoom, drift)
        plate = cv2.remap(self.plate, (cx + fx).astype(np.float32), (cy + fy).astype(np.float32),
                          cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        rx, ry = cx - P[0], cy - P[1]
        u = rx * self.dir[0] + ry * self.dir[1]
        v = rx * self.nrm[0] + ry * self.nrm[1]
        prof = np.exp(-(v / 240.0) ** 2)
        # a broad, slow swell of light travelling along the beam
        swell = 0.5 + 0.5 * np.cos(TAU * (self.sign * u / 1700.0 - self.swell_cyc * t / self.loop))
        breath = 0.025 + 0.02 * math.sin(self.breath_cyc * TAU * t / self.loop)
        core = np.exp(-((u / 650.0) ** 2 + (v / 190.0) ** 2))
        frame = plate * (1 + self.swell_amp * prof * swell + breath * core)[..., None]

        if r is not None:
            blur = 16.0 * (1 - float(ease_out(r / 0.8)))
            if blur > 0.3:
                frame = cv2.GaussianBlur(frame, (0, 0), blur * self.k)
            w = np.sqrt(u * u + (2.0 * v) ** 2)
            frame *= self.reveal_light(w, r)[..., None]

        frame += self._specks(t, r, zoom, drift)
        for s in self.sprites:
            self._draw_sprite(frame, s, t, r, zoom_par, drift)

        frame = np.where(frame > 0.86, 0.86 + 0.14 * (1 - np.exp(-(frame - 0.86) / 0.14)), frame)
        big = cv2.resize(frame, (OUT_W, OUT_H), interpolation=cv2.INTER_CUBIC)
        i = int(round((t + 100) * FPS))
        oy, ox = (i * 37) % 64, (i * 53) % 64
        big += (self.noise[oy:oy + OUT_H, ox:ox + OUT_W] * 0.003)[..., None]
        return np.clip(big * 255 + 0.5, 0, 255).astype(np.uint8)

    def _specks(self, t, r, zoom, drift):
        """Sparse dust in the light: each speck drifts a little, fades, reappears."""
        sp = self.specks
        layer_s = np.zeros((WORK_H, WORK_W), np.float32)
        layer_b = np.zeros((WORK_H, WORK_W), np.float32)
        P = self.core
        for i in range(len(sp["cyc"])):
            x = t * sp["cyc"][i] / self.loop + sp["ph"][i]
            life = x - math.floor(x)
            gen = int(math.floor(x)) % int(sp["cyc"][i])
            u0 = (hash01(i, gen, 1) - 0.5) * 2700
            v0 = (hash01(i, gen, 2) - 0.5) * 2 * 330 * hash01(i, gen, 3)
            u = u0 + self.sign * 70 * life
            v = v0 + 12 * math.sin(TAU * life + i)
            pt = P + u * self.dir + v * self.nrm
            a = sp["bright"][i] * math.sin(math.pi * life) ** 2 * math.exp(-(v / 330.0) ** 2)
            if r is not None:
                a *= float(self.reveal_light(np.array(math.hypot(u, 2 * v)), r))
            X = ((pt[0] - P[0]) * zoom + P[0] + drift[0]) * self.k
            Y = ((pt[1] - P[1]) * zoom + P[1] + drift[1]) * self.k
            if a < 0.01 or not (1 <= X < WORK_W - 2 and 1 <= Y < WORK_H - 2):
                continue
            x0, y0 = int(X), int(Y)
            ax, ay = X - x0, Y - y0
            tgt = layer_b if sp["big"][i] else layer_s
            tgt[y0, x0] += a * (1 - ax) * (1 - ay)
            tgt[y0, x0 + 1] += a * ax * (1 - ay)
            tgt[y0 + 1, x0] += a * (1 - ax) * ay
            tgt[y0 + 1, x0 + 1] += a * ax * ay
        glow = (cv2.GaussianBlur(layer_s, (0, 0), 1.6) * 7.0
                + cv2.GaussianBlur(layer_b, (0, 0), 4.5) * 30.0
                + cv2.GaussianBlur(layer_s + layer_b, (0, 0), 12.0) * 22.0)
        tint = cv2.resize(self.tint, (WORK_W, WORK_H), interpolation=cv2.INTER_LINEAR)
        return glow[..., None] * (0.5 * tint + 0.5) * 0.6

    def _draw_sprite(self, frame, s, t, r, zoom_par, drift):
        anchored = bool(s["sides"])
        # continuous float
        ph = TAU * t / self.loop
        off = np.array([s["amp"] * math.sin(s["kx"] * ph + s["px"]),
                        s["amp"] * 0.8 * math.sin(s["ky"] * ph + s["py"])])
        rot = 0.0 if anchored else s["rot_amp"] * math.sin(s["kr"] * ph + s["pr"])
        if anchored:
            if "top" in s["sides"] or "bottom" in s["sides"]:
                off[1] = 0
            if "left" in s["sides"] or "right" in s["sides"]:
                off[0] = 0
        g = self.groups[s["group"]]
        off = off + np.array([g["sx"] * 8.0 * (1 - math.cos(ph)) / 2,
                              g["sy"] * 5.0 * (1 - math.cos(2 * ph + g["ph"])) / 2])
        scale = 1.0
        gain = 1.0 + 0.07 * math.sin(2 * ph + s["pg"])   # the neon breathes softly
        blur = 0.0
        if r is not None:
            q = (r - s["start"]) / s["dur"]
            if q <= 0:
                return
            q = min(q, 1.0)
            e = float(ease_out_soft(q))
            gain *= float(smooth(q / 0.75))
            blur = 7.0 * (1 - e)
            if anchored:
                scale *= 0.94 + 0.06 * e
            else:
                scale *= 0.86 + 0.14 * e
                rot += s["rot0"] * (1 - e)
                off = off + s["to_core"] * 30.0 * (1 - e)
        self._blit(frame, s, scale, rot, off, gain, blur, zoom_par, drift)

    def _blit(self, frame, s, scale, rot, off, gain, blur, zoom_par, drift):
        """Add one shape to the frame: turned and scaled about its pivot, moved by off."""
        a = math.radians(rot)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * scale
        piv = s["pivot"]
        C = np.eye(2) * zoom_par * self.k
        c_t = (-self.core * zoom_par + self.core + drift) * self.k
        A = C @ R
        b = C @ (piv - R @ piv + off) + c_t + A @ s["origin"]
        A = A / s["res"]                     # from the shape's own pixels
        h, w = s["data"].shape[:2]
        corners = np.array([[0, 0], [w, 0], [0, h], [w, h]], np.float64) @ A.T + b
        pad = int(3 * blur * self.k) + 2
        x0 = max(int(math.floor(corners[:, 0].min())) - pad, 0)
        y0 = max(int(math.floor(corners[:, 1].min())) - pad, 0)
        x1 = min(int(math.ceil(corners[:, 0].max())) + pad, WORK_W)
        y1 = min(int(math.ceil(corners[:, 1].max())) + pad, WORK_H)
        if x1 <= x0 or y1 <= y0:
            return
        M = np.hstack([A, (b - np.array([x0, y0]))[:, None]]).astype(np.float32)
        warped = cv2.warpAffine(s["data"], M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if blur > 0.3:
            warped = cv2.GaussianBlur(warped, (0, 0), blur * self.k, borderType=cv2.BORDER_REPLICATE)
        frame[y0:y1, x0:x1] += warped * gain


# ------------------------------------------------------------- pipeline ---
_SCENE = None


def _init(variant):
    global _SCENE
    cv2.setNumThreads(1)
    _SCENE = ScreenScene(variant)


def _reveal_frame(i):
    n = int(round(REVEAL * FPS))
    return _SCENE.render(-REVEAL + i / FPS, r=i / n).tobytes()


def _loop_frame(i):
    return _SCENE.render(i / FPS).tobytes()


def encode(variant, part, workers):
    os.makedirs(OUTPUT, exist_ok=True)
    path = os.path.join(OUTPUT, f"screen_{variant}_{part}.mp4")
    n = int(round((REVEAL if part == "reveal" else LOOP) * FPS))
    fn = _reveal_frame if part == "reveal" else _loop_frame
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-x264-params", "aq-mode=3",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.Pool(workers, initializer=_init, initargs=(variant,)) as pool:
        for k, buf in enumerate(pool.imap(fn, range(n))):
            enc.stdin.write(buf)
            if k % 60 == 0:
                print(f"  {variant} {part}: frame {k}/{n}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("wrote", path, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["a", "b"], nargs="*", default=["a", "b"])
    ap.add_argument("--part", choices=["reveal", "loop"], nargs="*", default=["reveal", "loop"])
    ap.add_argument("--stills", help="comma-separated times; negative = inside the reveal")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    for v in args.variant:
        if args.stills:
            sc = ScreenScene(v)
            os.makedirs(os.path.join(BUILD, "stills"), exist_ok=True)
            for ts in args.stills.split(","):
                t = float(ts)
                r = (t + REVEAL) / REVEAL if t < 0 else None
                p = os.path.join(BUILD, "stills", f"screen_{v}_{t:+06.2f}.png")
                cv2.imwrite(p, sc.render(t, r))
                print("wrote", p)
            continue
        for part in args.part:
            encode(v, part, args.workers)


if __name__ == "__main__":
    main()
