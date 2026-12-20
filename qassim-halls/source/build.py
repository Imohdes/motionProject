"""Generate hall screens (Qassim identity, Tabuk hall layout) as HTML + PNG."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- style constants (measured from the Qassim / Tabuk screens) ----
GREEN = (0, 171, 100)
NAVY = (0, 86, 140)
ORANGE = (222, 125, 45)
ROW_PITCH = 38

CSS = """
@font-face{font-family:SST;src:url('FONTS/SSTArabic-Roman.ttf');font-weight:400}
@font-face{font-family:SST;src:url('FONTS/SSTArabic-Medium.ttf');font-weight:500}
@font-face{font-family:SST;src:url('FONTS/SSTArabic-Bold.ttf');font-weight:700}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1125px;height:2000px;overflow:hidden}
body{position:relative;background:url('BG') 0 0/1125px 2000px no-repeat;font-family:SST;color:#fff;direction:rtl}
.abs{position:absolute}
.t{position:absolute;display:flex;align-items:center;justify-content:center;white-space:nowrap;line-height:1}
.title{font-weight:TITLE_WEIGHT;font-size:TITLE_SIZEpx;transform:translateY(TITLE_SHIFTpx)}
.heading{font-weight:HEAD_WEIGHT;font-size:HEAD_SIZEpx;justify-content:flex-start;transform:translateY(HEAD_SHIFTpx)}
.bar{background:rgb(GREEN_RGB)}
.hdr{border-radius:12px}
.hdr-title{background:linear-gradient(to left,rgba(GREEN_RGB,1) 0%,rgba(GREEN_RGB,.6) 32%,rgba(GREEN_RGB,.2) 76%,rgba(GREEN_RGB,0) 100%)}
.hdr-navy{background:linear-gradient(to bottom,rgba(NAVY_RGB,.87),rgba(NAVY_RGB,0))}
.hdr-orange{background:linear-gradient(to right,rgba(ORANGE_RGB,1),rgba(ORANGE_RGB,0))}
.hdr-none{background:none}
.hlabel{font-weight:HDR_WEIGHT;font-size:HDR_SIZEpx;transform:translateY(HDR_SHIFTpx)}
.rows{border-radius:14px;background:rgba(255,255,255,.06)}
.cell{font-weight:ROW_WEIGHT;font-size:ROW_SIZEpx;transform:translateY(ROW_SHIFTpx)}
.heading{gap:PILL_GAPpx}
/* date pill: same orange and type as the Qassim day-screen date pill, compact */
.pill{display:inline-flex;align-items:center;justify-content:center;height:PILL_Hpx;padding:0 PILL_PADpx;border-radius:PILL_Rpx;background:rgb(221,123,44);
 font-weight:700;font-size:PILL_SIZEpx;transform:translateY(PILL_SHIFTpx)}
.pill::before{content:'';display:none}
/* track tags */
.tpill{display:inline-flex;align-items:center;justify-content:center;width:PILL_TRACK_Wpx;height:PILL_TRACK_Hpx;border-radius:999px;
 font-weight:500;font-size:PILL_TRACK_SIZEpx;box-shadow:inset 0 0 0 1px rgba(255,255,255,.16)}
.sign{position:absolute;width:26px;height:30px;background:url('SIGN') 0 0/26px 30px no-repeat}
"""


def style(params):
    css = CSS
    for k, v in params.items():
        css = css.replace(k, str(v))
    return css


def render_page(sections, title, params, title_box, out_html, extras=()):
    """sections: list of dicts with geometry and rows; extras: raw elements (e.g. a date pill)."""
    el = list(extras)
    if title:
        x0, y0, x1, y1 = title_box
        el.append(f'<div class="t title" style="left:{x0}px;top:{y0}px;width:{x1-x0}px;height:{y1-y0}px">{title}</div>')
    for s in sections:
        bt = s["bar_top"]
        acc = s.get("accent")
        bar_bg = f'background:rgb({acc});' if acc else ''
        el.append(f'<div class="abs bar" style="{bar_bg}left:{s["bar_x"]}px;top:{bt}px;width:10px;height:{s["bar_h"]}px"></div>')
        date = s.get("date")
        pill = f'<span class="pill">{date}</span>' if date else ''
        el.append(f'<div class="t heading" style="right:{1125 - s["head_right"]}px;top:{bt + s["head_dy"]}px;width:700px;height:{s["bar_h"]}px"><span>{s["heading"]}</span>{pill}</div>')
        ht = s["hdr_top"]
        hh = s.get("hdr_h", 60)
        pitch = s.get("pitch", ROW_PITCH)
        for col in s["cols"]:
            x0, x1 = col["x"]
            hbg = ''
            if acc and col["hdr"] == "title":
                hbg = (f'background:linear-gradient(to left,rgba({acc},1) 0%,rgba({acc},.6) 32%,'
                       f'rgba({acc},.2) 76%,rgba({acc},0) 100%);')
            el.append(f'<div class="abs hdr hdr-{col["hdr"]}" style="{hbg}left:{x0}px;top:{ht}px;width:{x1-x0}px;height:{hh}px"></div>')
            lx0, lw = (col["label_cx"] - 150, 300) if col.get("label_cx") else (x0, x1 - x0)
            el.append(f'<div class="t hlabel" style="left:{lx0}px;top:{ht + params.get("HDR_DY", 0)}px;width:{lw}px;height:{hh}px">{col["label"]}</div>')
        rt = s["rows_top"]
        n = len(s["rows"])
        rh = s["pad_top"] + (n - 1) * pitch + s["pad_bot"]
        for ci, col in enumerate(s["cols"]):
            x0, x1 = col["x"]
            el.append(f'<div class="abs rows" style="left:{x0}px;top:{rt}px;width:{x1-x0}px;height:{rh}px"></div>')
            for k, row in enumerate(s["rows"]):
                cy = rt + s["pad_top"] + k * pitch + params.get("ROW_DY", 0)
                txt = row["cells"][ci]
                pad = col.get("pad", 10)
                lx, rx = x0 + pad, x1 - pad
                extra = ''
                if ci == col.get("sign_col_index", -1) and row.get("sign"):
                    # icon at the right edge of the title column (as on the Qassim screens);
                    # the text stays centred on the column unless it would touch the icon
                    il = x1 - col.get("sign_inset", 14) - 26
                    el.append(f'<div class="sign" style="left:{il}px;top:{cy - 15 + params.get("SIGN_DY", 0)}px"></div>')
                    extra = f' data-limit="{il - 8 - lx}"'
                fs = f'font-size:{col["size"]}px;' if col.get("size") else ''
                fw = f'font-weight:{col["weight"]};' if col.get("weight") else ''
                if col.get("pills"):
                    # track tag: solid identity colour per track
                    bg, fg = col["pills"][txt]
                    txt = f'<span class="tpill" style="background:{bg};color:{fg}">{txt}</span>'
                el.append(f'<div class="t cell fit"{extra} style="{fs}{fw}left:{lx}px;top:{cy - 19}px;width:{rx-lx}px;height:38px">{txt}</div>')
    html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>{title or 'calib'}</title>
<style>{style(params)}</style></head><body>
{''.join(el)}
<script>
// shrink only the cells whose text is wider than its column (as on the Tabuk screen)
function fit(){{for(const c of document.querySelectorAll('.fit')){{let s=parseFloat(getComputedStyle(c).fontSize);const span=document.createElement('span');span.innerHTML=c.innerHTML;c.innerHTML='';c.appendChild(span);
const W=c.clientWidth;const lim=c.dataset.limit?parseFloat(c.dataset.limit):null;
if(lim!==null){{const w=span.getBoundingClientRect().width;if(W/2+w/2>lim){{c.style.width=lim+'px'}}}}
while(span.getBoundingClientRect().width>c.clientWidth&&s>12){{s-=0.25;c.style.fontSize=s+'px'}}}}document.body.dataset.ready=1}}
document.fonts.ready.then(fit);
</script></body></html>"""
    open(out_html, "w").write(html)


def shoot(html, png, scale=1):
    env = {**os.environ, "NODE_PATH": subprocess.check_output(["npm", "root", "-g"]).decode().strip()}
    subprocess.run(["node", os.path.join(HERE, "shoot.js"), os.path.abspath(html), os.path.abspath(png), str(scale)], check=True, env=env)
