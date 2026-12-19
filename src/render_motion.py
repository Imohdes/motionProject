"""One-minute main-screen motion, no reveal: the scene is alive from the first frame.

The shapes drift in a slow, wide current (neighbours move together, so the
clusters stay composed), each one also sways, turns and breathes on its own;
a soft wave of glow runs through the neon; the light flows and swells along
the beam; the camera floats in a slow push and pan. Every motion repeats
exactly once a minute, so the clip also loops without a seam.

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
from render_screen import FPS, OUT_H, OUT_W, TAU, ScreenScene

DURATION = 60.0


class MotionScene(ScreenScene):
    loop = DURATION
    swell_amp, swell_cyc, breath_cyc = 0.10, 4, 6

    def __init__(self, variant):
        super().__init__(variant)
        rng = np.random.default_rng(101 if variant == "a" else 202)
        centers = np.array([s["center"] for s in self.sprites])
        for i, s in enumerate(self.sprites):
            dist = np.linalg.norm(centers - s["center"], axis=1)
            dist[i] = np.inf
            size = float(max(s["data"].shape[:2]))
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

    def _build_flow(self, rng):
        k = 7
        self.flow = dict(
            ang=rng.uniform(0, TAU, k), wl=rng.uniform(450, 1400, k),
            amp=rng.uniform(7, 14, k), cyc=rng.integers(2, 6, k),
            ph=rng.uniform(0, TAU, k), dang=rng.uniform(0, TAU, k),
        )

    def _build_specks(self, rng):
        n = 80
        self.specks = dict(
            cyc=rng.integers(6, 11, n), ph=rng.uniform(0, 1, n),
            bright=rng.uniform(0.35, 1.0, n), big=rng.random(n) < 0.25,
        )

    def camera(self, t, r=None):
        """Slow float: push between 1.0x and 1.045x and pan, never past the edges."""
        ph = TAU * t / self.loop
        c = self.cam
        z = 1.0225 + 0.0225 * math.sin(ph + c["pz"])
        room_x = min(self.core[0], self.cw - self.core[0]) * (z - 1) * 0.9
        room_y = min(self.core[1], self.ch - self.core[1]) * (z - 1) * 0.9
        drift = np.array([room_x * math.sin(ph + c["px"]),
                          room_y * math.sin(2 * ph + c["py"])], np.float32)
        z_par = 1 + (z - 1) * 1.5          # shapes sit nearer the lens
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
        ph = TAU * t / self.loop
        off = self._current_at(s["center"], t) * s["depth"]
        off += np.array([s["wob"] * math.sin(s["kwx"] * ph + s["px"]),
                         s["wob"] * math.sin(s["kwy"] * ph + s["py"])])
        anchored = bool(s["sides"])
        if anchored:
            # shapes cut by the screen edge slide along it, never away from it
            if "top" in s["sides"] or "bottom" in s["sides"]:
                off[1] = 0
            if "left" in s["sides"] or "right" in s["sides"]:
                off[0] = 0
            rot = 0.0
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
        else:
            rot = s["rot_amp"] * math.sin(s["kr"] * ph + s["pr"])
        scale = 1 + s["scl_amp"] * math.sin(s["ks"] * ph + s["ps"])
        along = float((s["center"] - self.core) @ self.dir)
        gain = 1 + 0.10 * math.sin(3 * ph - self.sign * along / 260.0 + s["pg"])
        self._blit(frame, s, scale, rot, off, gain, 0.0, zoom_par, drift)


# ------------------------------------------------------------- pipeline ---
_SCENE = None


def _init(variant):
    global _SCENE
    cv2.setNumThreads(1)
    _SCENE = MotionScene(variant)


def _frame(i):
    return _SCENE.render(i / FPS).tobytes()


def encode(variant, workers):
    os.makedirs(OUTPUT, exist_ok=True)
    path = os.path.join(OUTPUT, f"motion_{variant}_60s.mp4")
    n = int(round(DURATION * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-x264-params", "aq-mode=3",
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
    ap.add_argument("--variant", choices=["a", "b"], nargs="*", default=["b", "a"])
    ap.add_argument("--stills", help="comma-separated times in seconds: preview PNGs only")
    ap.add_argument("--workers", type=int, default=3)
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
            encode(v, args.workers)


if __name__ == "__main__":
    main()
