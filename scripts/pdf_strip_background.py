"""Drop large-area shadings (the background gradient) from a PDF page and its forms,
keep small shadings (element fills, light rays). Usage: strip_bg.py in.pdf out.pdf frac"""
import sys
import pikepdf

def mul(a, b):
    return [a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3], a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3],
            a[4]*b[0]+a[5]*b[2]+b[4], a[4]*b[1]+a[5]*b[3]+b[5]]

def tp(m, x, y):
    return (m[0]*x+m[2]*y+m[4], m[1]*x+m[3]*y+m[5])

stats = {'drop': 0, 'keep': 0}
MODE = 'all'  # all | elements | streaks

def bbox_area(path):
    pts = [p for p in path if p is not None]
    if not pts:
        return 0.0
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (max(xs) - min(xs)) * (max(ys) - min(ys))

def poly_area(path):
    total = 0.0
    sub = []
    for p in path + [None]:
        if p is None:
            if len(sub) > 2:
                a = 0.0
                for i in range(len(sub)):
                    x1, y1 = sub[i]; x2, y2 = sub[(i+1) % len(sub)]
                    a += x1*y2 - x2*y1
                total += abs(a) / 2
            sub = []
        else:
            sub.append(p)
    return total

def process(stream, ctm0, page_area, frac, pdf, seen):
    ops = pikepdf.parse_content_stream(stream)
    ctm = list(ctm0); stack = []; clip_elong = 1.0; elong_stack = []
    path = []; clip_area = None; clip_stack = []
    out = []
    xobjs = stream.get('/Resources', {}).get('/XObject', {}) if '/Resources' in stream else {}
    for operands, op in ops:
        o = str(op)
        if o == 'q':
            stack.append(list(ctm)); clip_stack.append(clip_area); elong_stack.append(clip_elong)
        elif o == 'Q':
            ctm = stack.pop() if stack else ctm; clip_area = clip_stack.pop() if clip_stack else None
            clip_elong = elong_stack.pop() if elong_stack else 1.0
        elif o == 'cm':
            ctm = mul([float(v) for v in operands], ctm)
        elif o == 'm':
            path.append(None)
            path.append(tp(ctm, float(operands[0]), float(operands[1])))
        elif o == 'l':
            path.append(tp(ctm, float(operands[0]), float(operands[1])))
        elif o == 'c':
            for k in (0, 2, 4):
                path.append(tp(ctm, float(operands[k]), float(operands[k+1])))
        elif o in ('v', 'y'):
            for k in (0, 2):
                path.append(tp(ctm, float(operands[k]), float(operands[k+1])))
        elif o == 're':
            x, y, w, h = [float(v) for v in operands]
            path.append(None)
            for px, py in ((x, y), (x+w, y), (x+w, y+h), (x, y+h)):
                path.append(tp(ctm, px, py))
        elif o == 'W' or o == 'W*':
            if path:
                a = poly_area(path)
                elong = bbox_area(path) / max(a, 1e-6)
                if clip_area is None or a < clip_area:
                    clip_area = a; clip_elong = elong
        elif o in ('n', 'f', 'f*', 'F', 'S', 's', 'b', 'b*', 'B', 'B*'):
            path = []
            if MODE == 'streaks' and o != 'n':
                out.append(([], pikepdf.Operator('n')))
                continue
        elif o == 'sh':
            a = clip_area if clip_area is not None else page_area
            if a > frac * page_area:
                stats['drop'] += 1
                continue
            streak = clip_area is not None and clip_elong > 6
            if (MODE == 'elements' and streak) or (MODE == 'streaks' and not streak):
                stats['drop'] += 1
                continue
            stats['keep'] += 1
        elif o == 'Do':
            x = xobjs.get(operands[0]) if xobjs else None
            if x is not None and x.get('/Subtype') == '/Form' and x.objgen not in seen:
                seen.add(x.objgen)
                fm = [float(v) for v in x.get('/Matrix', [1, 0, 0, 1, 0, 0])]
                process(x, mul(fm, ctm), page_area, frac, pdf, seen)
        out.append((operands, op))
    data = pikepdf.unparse_content_stream(out)
    if isinstance(stream, pikepdf.Dictionary) and '/Contents' in stream:
        stream.Contents = pdf.make_stream(data)
    else:
        stream.write(data)

inp, outp, frac = sys.argv[1], sys.argv[2], float(sys.argv[3])
if len(sys.argv) > 4:
    MODE = sys.argv[4]
pdf = pikepdf.open(inp)
for pg in pdf.pages:
    mb = [float(v) for v in pg.obj.MediaBox]
    area = (mb[2]-mb[0])*(mb[3]-mb[1])
    process(pg.obj, [1, 0, 0, 1, 0, 0], area, frac, pdf, set())
pdf.save(outp)
print(stats)
