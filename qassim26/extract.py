import numpy as np, cv2, json
src = cv2.imread('../src.png')[:,:,::-1]
I = src.astype(np.float32)
mn = I.min(2); mx = I.max(2)
core = ((mn > 215) & ((mx-mn) < 45)).astype(np.uint8)
# keep only the regions we want (exclude logos/socials)
keep = np.zeros_like(core)
keep[850:1310, 150:1420] = 1    # headline
keep[1350:1450, 220:1370] = 1   # register text
keep[1540:1680, 250:1380] = 1   # cards content
core = core*keep
# remove isolated specks
n, lab, st, _ = cv2.connectedComponentsWithStats(core, 8)
for i in range(1,n):
    if st[i,4] < 6: core[lab==i]=0
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
edge = cv2.dilate(core, k(3))
hole = cv2.dilate(core, k(6))
B = cv2.inpaint(src[:,:,::-1].copy(), hole*255, 9, cv2.INPAINT_TELEA)[:,:,::-1].astype(np.float32)
a = ((I - B)/np.maximum(255.0 - B, 8.0)).mean(2)
a = np.clip(a, 0, 1)*edge
a[core>0] = np.maximum(a[core>0], 0.98)
a = np.clip(a,0,1)
alpha = (a*255).astype(np.uint8)
cv2.imwrite('alpha_full.png', alpha)
# split into named layers (orig coords): use components for headline lines
comp_src = cv2.dilate(core, k(2))
n, lab, st, cen = cv2.connectedComponentsWithStats(comp_src, 8)
line1 = np.zeros_like(core); line2a=np.zeros_like(core); line2b=np.zeros_like(core)
for i in range(1,n):
    x,y,w,h,area = st[i]
    if not (850<=y<1310 and 150<=x<1420): continue
    if y < 1120: line1[lab==i]=1
    elif x+w/2 > 630: line2a[lab==i]=1   # وتتسع
    else: line2b[lab==i]=1               # الآفاق
regions = {
 'h1': line1, 'h2a': line2a, 'h2b': line2b,
}
def box(y0,y1,x0,x1):
    m=np.zeros_like(core); m[y0:y1,x0:x1]=1; return m
regions['reg'] = box(1350,1450,220,1370)
regions['card_date'] = box(1540,1680,1020,1380)
regions['card_time'] = box(1540,1680,640,960)
regions['card_loc']  = box(1540,1680,250,560)
meta={}
for name,m in regions.items():
    m = cv2.dilate(m.astype(np.uint8), k(4))
    al = (alpha*(m>0)).astype(np.uint8)
    ys,xs = np.where(al>3)
    y0,y1,x0,x1 = ys.min()-4, ys.max()+5, xs.min()-4, xs.max()+5
    rgba = np.dstack([np.full((y1-y0,x1-x0,3),255,np.uint8), al[y0:y1,x0:x1]])
    cv2.imwrite(f'L_{name}.png', cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    meta[name]=[int(x0),int(y0),int(x1),int(y1)]
json.dump(meta, open('layers.json','w'), indent=1)
print(meta)
# preview on dark bg
prev = np.zeros_like(src); prev[:]= (20,40,80)
a3 = (alpha/255.0)[...,None]
prev = (prev*(1-a3) + 255*a3).astype(np.uint8)
cv2.imwrite('alpha_preview.png', prev[840:1700,150:1420,::-1])
