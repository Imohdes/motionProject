"""Procedural, seamlessly looping animation of a still backdrop (no new elements):
- light flows along the glow (low-frequency displacement, strongest inside the beam)
- a soft light sweep travels along the beam
- neon shapes breathe (glow pulse, per-shape phase) and float a few pixels
- very slow camera drift
Every motion term is periodic in P, so frame(t) == frame(t + P).
Use as a module: A = BgAnim(path); A.frame(t, P) -> float32 BGR (1080x1920)."""
import numpy as np, cv2

class BgAnim:
    def __init__(self, path):
        self.B = cv2.imread(path).astype(np.float32)
        H, W = self.B.shape[:2]; self.H, self.W = H, W
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(np.float32)
        lum = self.B.mean(2)
        g = cv2.GaussianBlur(lum, (0, 0), 40)
        self.G = np.clip((g - np.percentile(g, 40)) / (np.percentile(g, 99) - np.percentile(g, 40)), 0, 1)   # beam mask
        # beam axis from the brightest ridge: principal direction of bright pixels
        ys, xs = np.where(self.G > 0.6)
        c = np.cov(np.vstack([xs, ys])); ev, evec = np.linalg.eigh(c)
        d = evec[:, np.argmax(ev)]; d = d if d[1] > 0 else -d
        self.dir = d / np.linalg.norm(d); self.ctr = np.array([xs.mean(), ys.mean()])
        self.along = (self.xx - self.ctr[0]) * self.dir[0] + (self.yy - self.ctr[1]) * self.dir[1]
        self.across = -(self.xx - self.ctr[0]) * self.dir[1] + (self.yy - self.ctr[1]) * self.dir[0]
        # neon shapes: crisp, saturated detail away from the beam
        detail = np.abs(lum - cv2.GaussianBlur(lum, (0, 0), 5))
        sat = self.B.max(2) - self.B.min(2)
        m = ((detail > 9) & (sat > 60)).astype(np.float32)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        self.S = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((15, 15), np.uint8)), (0, 0), 10) * 1.6, 0, 1)
        # per-shape phase field (smooth random) so shapes pulse out of sync
        rng = np.random.default_rng(11)
        ph = cv2.resize(rng.random((8, 5)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        self.phase = ph * 2 * np.pi

    def frame(self, t, P):
        w = 2 * np.pi * t / P
        B, H, W = self.B, self.H, self.W
        # flowing light: displacement along the beam, varying across it
        k1, k2 = 2 * np.pi / 900, 2 * np.pi / 520
        flow = (np.sin(self.across * k1 + w) * 9 + np.sin(self.across * k2 - 2 * w + 1.3) * 5) * self.G
        side = np.sin(self.along * k2 + w * 2) * 3 * self.G
        # shapes float gently (independent of beam)
        fx = self.S * 3.0 * np.sin(w + self.phase)
        fy = self.S * 4.0 * np.cos(w + self.phase * 0.7)
        mapx = (self.xx - flow * self.dir[0] - side * (-self.dir[1]) - fx).astype(np.float32)
        mapy = (self.yy - flow * self.dir[1] - side * self.dir[0] - fy).astype(np.float32)
        F = cv2.remap(B, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # beam breathing + a soft sweep travelling along the beam
        L = (self.along.max() - self.along.min())
        pos = self.along.min() + ((t / P * 2) % 1.0) * L
        sweep = np.exp(-((self.along - pos) / 260) ** 2) * np.exp(-(self.across / 380) ** 2) * self.G
        F = F * (1 + 0.05 * np.sin(w * 3) * self.G[..., None])
        F = 255 - (255 - F) * (1 - 0.22 * sweep[..., None])          # screen-like brighten
        # neon glow pulse
        pulse = 1 + 0.22 * np.sin(w * 4 + self.phase) * self.S
        F = F * pulse[..., None]
        # slow camera drift (periodic)
        z = 1.02 + 0.006 * np.sin(w)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0.15 * np.sin(w), z)
        M[0, 2] += 6 * np.sin(w); M[1, 2] += 5 * np.cos(w)
        F = cv2.warpAffine(F, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return np.clip(F, 0, 255)

if __name__ == "__main__":
    import sys, subprocess
    src, out, P = sys.argv[1], sys.argv[2], float(sys.argv[3])
    A = BgAnim(src); FPS = 24; N = int(round(P * FPS))
    if "--preview" in sys.argv:
        for t in [float(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
            cv2.imwrite(f"{out}_t{t}.png", A.frame(t, P).astype(np.uint8))
        cv2.imwrite(out + "_shapes_mask.png", (A.S * 255).astype(np.uint8)); cv2.imwrite(out + "_beam_mask.png", (A.G * 255).astype(np.uint8))
        sys.exit()
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(N): enc.stdin.write(A.frame(k / FPS, P).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); print("frames", N)
