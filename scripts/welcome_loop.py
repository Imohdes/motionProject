"""Seamless welcome loop from a frame sequence: rest hold -> ease-in forward -> turn -> reverse -> ease-out to rest.
Fractional source times are rendered with bidirectional optical-flow interpolation (DIS).
welcome_loop.py <frames_dir> <out_noaudio.mp4> [hold_frames] [ramp_frames]"""
import sys, glob, subprocess
import numpy as np, cv2

fdir, out = sys.argv[1], sys.argv[2]
HOLD = int(sys.argv[3]) if len(sys.argv) > 3 else 12
RAMP = float(sys.argv[4]) if len(sys.argv) > 4 else 14
files = sorted(glob.glob(f"{fdir}/f_*.png"))
F = [cv2.imread(f) for f in files]
N = len(F); H, W = F[0].shape[:2]
G = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in F]
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
flow_cache = {}

def flows(i):
    if i not in flow_cache:
        flow_cache[i] = (dis.calc(G[i], G[i + 1], None), dis.calc(G[i + 1], G[i], None))
    return flow_cache[i]

def sample(s):
    s = min(max(s, 0.0), N - 1.0)
    i = int(np.floor(s)); a = s - i
    if a < 1e-3 or i >= N - 1: return F[min(i, N - 1)]
    if a > 1 - 1e-3: return F[i + 1]
    f01, f10 = flows(i)
    # backward-warp both neighbours to time a (linear motion assumption), then blend
    w0 = cv2.remap(F[i], xx - a * f01[..., 0], yy - a * f01[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    w1 = cv2.remap(F[i + 1], xx - (1 - a) * f10[..., 0], yy - (1 - a) * f10[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return np.clip(w0.astype(np.float32) * (1 - a) + w1.astype(np.float32) * a, 0, 255).astype(np.uint8)

# forward source-time curve with an ease-in ramp at the start (speed 0 -> 1 over RAMP output frames)
L = N - 1
fwd = []
t = 0.0
while True:
    s = t * t / (2 * RAMP) if t < RAMP else t - RAMP / 2
    if s >= L: break
    fwd.append(s); t += 1
fwd.append(float(L))
times = [0.0] * HOLD + fwd + fwd[::-1][1:-1]      # reverse mirrors the ease -> eases out into the rest pose
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "25", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for s in times: enc.stdin.write(sample(s).tobytes())
enc.stdin.close(); enc.wait()
print("frames", len(times), "duration", len(times) / 25)
