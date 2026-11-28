"""Join two vertical clips (A then B) with a glow dissolve on the shared set.
merge_two.py A.mp4 B.mp4 out_noaudio.mp4 pad_frames dissolve_frames"""
import sys, subprocess
import numpy as np, cv2
A, B, out = sys.argv[1:4]; PAD, D = int(sys.argv[4]), int(sys.argv[5])
def frames(p):
    c = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr
FA, FB = frames(A), frames(B)
FA = FA + [FA[-1]] * PAD
start_b = len(FA) - D
T = len(FA) + len(FB) - D
H, W = FA[0].shape[:2]
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "25", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for k in range(T):
    if k < start_b:
        f = FA[k].astype(np.float32)
    elif k >= len(FA):
        f = FB[k - start_b].astype(np.float32)
    else:
        i = k - start_b; u = i / (D - 1)
        a = u * u * (3 - 2 * u)
        f = FA[k].astype(np.float32) * (1 - a) + FB[i].astype(np.float32) * a
        glow = np.sin(np.pi * u) * 0.32                      # soft studio-light bloom at the midpoint
        bloom = cv2.GaussianBlur(f, (0, 0), 28)
        f = 255 - (255 - f) * (255 - bloom * glow) / 255
    f *= min(1.0, (k + 1) / 8, (T - k) / 15)               # fade in / fade out
    enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("frames", T, "duration", T / 25, "B starts at", start_b / 25, "s")
