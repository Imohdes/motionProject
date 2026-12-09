"""Smooth, professional looping animation of a still backdrop (no new elements, no warping):
- the light beam sways slowly as a whole (rigid, sub-pixel) and breathes softly
- one wide, soft light pass travels along the beam per loop
- neon shapes float gently (rigid per-region shift) and glow softly, out of phase
- very slow push-in / pull-out of the whole frame
All terms use 1-2 cycles per loop period P, so the loop is seamless and motion stays slow.
Use as a module: A = BgAnim(path); A.frame(t, P) -> float32 BGR."""
import numpy as np, cv2

def ease_wave(w):                     # smooth periodic wave with softer turnarounds than a sine
    return np.sin(w) * (1 - 0.15 * np.cos(2 * w))

class BgAnim:
    def __init__(self, path):
        self.B = cv2.imread(path).astype(np.float32)
        H, W = self.B.shape[:2]; self.H, self.W = H, W
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(np.float32)
        lum = self.B.mean(2)
        g = cv2.GaussianBlur(lum, (0, 0), 40)
        self.G = np.clip((g - np.percentile(g, 40)) / (np.percentile(g, 99) - np.percentile(g, 40)), 0, 1)
        ys, xs = np.where(self.G > 0.6)
        c = np.cov(np.vstack([xs, ys])); ev, evec = np.linalg.eigh(c)
        d = evec[:, np.argmax(ev)]; d = d if d[1] > 0 else -d
        self.dir = d / np.linalg.norm(d); self.ctr = np.array([xs.mean(), ys.mean()])
        self.along = (self.xx - self.ctr[0]) * self.dir[0] + (self.yy - self.ctr[1]) * self.dir[1]
        self.across = -(self.xx - self.ctr[0]) * self.dir[1] + (self.yy - self.ctr[1]) * self.dir[0]
        # neon shapes mask (crisp saturated detail), split into separate shapes for independent float
        detail = np.abs(lum - cv2.GaussianBlur(lum, (0, 0), 5))
        sat = self.B.max(2) - self.B.min(2)
        m = ((detail > 9) & (sat > 60)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        m = cv2.dilate(m, np.ones((21, 21), np.uint8))
        n, lab = cv2.connectedComponents(m)
        self.shapes = []
        rng = np.random.default_rng(7)
        for i in range(1, n):
            mk = (lab == i).astype(np.float32)
            if mk.sum() < 400: continue
            mk = cv2.GaussianBlur(mk, (0, 0), 8)
            self.shapes.append((mk, rng.uniform(0, 2 * np.pi), rng.uniform(2.5, 5.0), rng.choice([1, 2])))
        self.S = np.clip(sum(s[0] for s in self.shapes) if self.shapes else np.zeros((H, W), np.float32), 0, 1)
        # background with shapes softly removed (so moving shapes don't leave copies behind)
        clean = self.B.copy(); valid = (1 - np.clip(self.S * 1.5, 0, 1))
        num = cv2.GaussianBlur(self.B * valid[..., None], (0, 0), 25); den = cv2.GaussianBlur(valid, (0, 0), 25)[..., None]
        self.Bclean = clean * (1 - self.S[..., None]) + (num / np.maximum(den, 1e-3)) * self.S[..., None]

    def frame(self, t, P):
        w = 2 * np.pi * t / P
        H, W = self.H, self.W
        # 1) beam sways rigidly across its axis (very slow), breathes softly
        sway = 10.0 * ease_wave(w) + 3.0 * np.sin(2 * w + 0.8)
        M = np.float32([[1, 0, -sway * self.dir[1]], [0, 1, sway * self.dir[0]]])
        beam = cv2.warpAffine(self.Bclean, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        Gs = cv2.warpAffine(self.G, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        F = self.Bclean * (1 - Gs[..., None] * 0.85) + beam * (Gs[..., None] * 0.85)
        F = F * (1 + 0.04 * np.sin(2 * w + 1.7) * Gs[..., None])
        # 2) one wide soft light pass along the beam per loop
        L = self.along.max() - self.along.min()
        u = (t / P) % 1.0
        pos = self.along.min() - 400 + u * (L + 800)
        sweep = np.exp(-((self.along - pos) / 420) ** 2) * np.exp(-(self.across / 420) ** 2) * self.G
        F = 255 - (255 - F) * (1 - 0.16 * sweep[..., None])
        # 3) shapes float and glow, each with its own phase
        for mk, ph, amp, cyc in self.shapes:
            dx = amp * 0.6 * np.sin(cyc * w + ph); dy = amp * np.cos(cyc * w + ph * 0.7)
            Ms = np.float32([[1, 0, dx], [0, 1, dy]])
            src = cv2.warpAffine(self.B * mk[..., None], Ms, (W, H), flags=cv2.INTER_LINEAR)
            mks = cv2.warpAffine(mk, Ms, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            glow = 1 + 0.12 * np.sin(2 * w + ph)
            F = F * (1 - mks) + src * glow
        # 4) slow push-in / pull-out, no rotation
        z = 1.025 + 0.012 * np.sin(w - np.pi / 2)
        Mz = cv2.getRotationMatrix2D((W / 2, H * 0.45), 0, z)
        F = cv2.warpAffine(F, Mz, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        return np.clip(F, 0, 255)

if __name__ == "__main__":
    import sys, subprocess
    src, out, P = sys.argv[1], sys.argv[2], float(sys.argv[3])
    A = BgAnim(src); FPS = 24; N = int(round(P * FPS))
    if "--preview" in sys.argv:
        for t in [float(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
            cv2.imwrite(f"{out}_t{t}.png", A.frame(t, P).astype(np.uint8))
        print("shapes", len(A.shapes)); sys.exit()
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(N): enc.stdin.write(A.frame(k / FPS, P).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); print("frames", N)
