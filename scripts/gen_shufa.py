#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毛诗证境·书法幅生成器 v2（章法多样，不重复）

五种章法：条幅 tiao / 斗方 dou / 手卷 heng / 扇面 shan / 册页 ce
字库 Ma Shan Zheng（马善政毛笔楷，SIL OFL）→ fontTools 转轮廓路径 → 单文件自包含、零外链
每幅的形制、界格、落款位置、印（朱文/白文）按种子定，不与邻章重样。
一律标「摹写示意，非手迹影印」。
"""
import math, os, random

from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {
    "msz":  "MaShanZheng.ttf",          # 马善政毛笔楷 —— 楷势，拙重
    "zhi":  "ZhiMangXing-Regular.ttf",  # 志莽行书 —— 行草，连带多
    "long": "LongCang-Regular.ttf",     # 龙藏 —— 行楷，瘦劲
    "mao":  "LiuJianMaoCao-Regular.ttf",# 刘建毛草 —— 草书，奔放
    "xw":   "ZCOOLXiaoWei-Regular.ttf", # 站酷小薇 —— 刻本味，宜小字密行
}
_FOBJ = {}
OUT = os.path.join(ROOT, "docs/shufa")
CACHE = {}


def fobj(key):
    if key not in _FOBJ:
        _FOBJ[key] = TTFont(os.path.join(ROOT, "assets/fonts", FONTS[key]))
    return _FOBJ[key]
PAPERS = ["#F6F2E8", "#F4EFE3", "#F7F4EC", "#F3ECDF"]
INK = "#1B1A18"
RED = "#9A3F31"
GREY = "#6B6357"


_FB = {}

def _fb():
    """字库缺字（如「飏」五款皆无）时，回落到系统 Noto Serif CJK SC，保证一幅里不漏字"""
    if "f" not in _FB:
        path = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
        _FB["f"] = TTFont(path, fontNumber=2) if os.path.exists(path) else None
    return _FB["f"]


def _gly_raw(ch, key):
    f = fobj(key)
    gs = f.getGlyphSet()
    nm = f.getBestCmap().get(ord(ch))
    if not nm:
        return None
    pen = SVGPathPen(gs)
    gs[nm].draw(pen)
    return pen.getCommands()


def gly(ch, key="msz"):
    ck = (key, ch)
    if ck not in CACHE:
        CACHE[ck] = _gly_raw(ch, key)
        if CACHE[ck] is None:
            fb = _fb()
            if fb is not None:
                gs = fb.getGlyphSet()
                nm = fb.getBestCmap().get(ord(ch))
            if fb is not None and nm:
                pen = SVGPathPen(gs)
                gs[nm].draw(pen)
                CACHE[ck] = pen.getCommands()
    return CACHE[ck]


def char(ch, x, y, size, rot=0.0, ink=INK, op=1.0, font="msz"):
    d = gly(ch, font)
    if d is None and font != "msz":
        d = gly(ch, "msz")
    if not d:
        return ""
    k = size / 1000.0
    if rot:
        return ('<path d="%s" transform="rotate(%.3f %.2f %.2f) translate(%.2f %.2f) scale(%.4f %.4f)"'
                ' fill="%s" opacity="%.2f"/>' % (d, rot, x, y, x, y, k, -k, ink, op))
    return ('<path d="%s" transform="translate(%.2f %.2f) scale(%.4f %.4f)" fill="%s" opacity="%.2f"/>'
            % (d, x, y, k, -k, ink, op))


def seal(x, y, s, quad, kind="zhu", font="msz"):
    o = []
    if kind == "bai":
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity="0.88"/>'
                 % (x, y, s, s, RED))
    else:
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="2.2"/>'
                 % (x, y, s, s, RED))
    cell = s / 2.0
    sz = s * 0.40
    fg = "#F6F2E8" if kind == "bai" else RED
    for i, chin in enumerate(quad):
        cx = x + cell * (i % 2) + cell / 2
        cy = y + cell * (i // 2) + cell / 2
        o.append(char(chin, cx - sz / 2, cy + sz * 0.34, sz, ink=fg, op=1.0, font=font))
    return "".join(o)


def pack(lines, per):
    cols, cur = [], ""
    for ln in lines:
        if len(ln) > per:
            if cur:
                cols.append(cur); cur = ""
            for i in range(0, len(ln), per):
                cols.append(ln[i:i + per])
            continue
        if cur and len(cur) + len(ln) > per:
            cols.append(cur); cur = ""
        cur += ln
    if cur:
        cols.append(cur)
    return cols


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def title_block(p, x, y, F, size=0.56, font="msz"):
    o = []
    for i, ch in enumerate(p["title"]):
        o.append(char(ch, x, y + i * F * 0.60, F * size, op=0.95, font=font))
    ty = y + len(p["title"]) * F * 0.60 + F * 0.42
    for i, ch in enumerate(p["sub"]):
        o.append(char(ch, x + F * 0.05, ty + i * F * 0.46, F * 0.36, op=0.9, font=font))
    return "".join(o)


def sign_tall(p, F):
    """落款总高（系年竖排 + 印）"""
    return len(p["year"]) * F * 0.44 + F * 0.22 + F * 0.74


def sign_block(p, x, y, F, kind="zhu2", font="msz", sfont="msz"):
    o = []
    yy = y
    for ch in p["year"]:
        o.append(char(ch, x, yy, F * 0.38, op=0.9, font=font))
        yy += F * 0.44
    if kind == "zhu2":
        o.append(seal(x - F * 0.06, yy + F * 0.18, F * 0.70, ["毛", "诗", "证", "境"], "zhu", sfont))
    else:
        o.append(seal(x - F * 0.06, yy + F * 0.18, F * 0.60, ["证", "境", "毛", "诗"], "bai", sfont))
    return "".join(o)


def frame(W, H, paper, style):
    o = [f'<rect width="{W}" height="{H}" fill="{paper}"/>']
    if style == "双框":
        o.append(f'<rect x="46" y="52" width="{W-92}" height="{H-104}" fill="none" stroke="#C9BFAB" stroke-width="1"/>')
        o.append(f'<rect x="53" y="59" width="{W-106}" height="{H-118}" fill="none" stroke="#DCD3C1" stroke-width="0.6"/>')
    elif style == "单框":
        o.append(f'<rect x="40" y="46" width="{W-80}" height="{H-92}" fill="none" stroke="#CDC3AF" stroke-width="1"/>')
    elif style == "单体":
        o.append(f'<rect x="46" y="44" width="{W-92}" height="{H-88}" fill="none" stroke="#D2C8B4" stroke-width="0.9"/>')
    return "".join(o)


NAME = {"msz": "马善政毛笔楷", "zhi": "志莽行书", "long": "龙藏行楷", "mao": "刘建毛草", "xw": "站酷小薇"}


def note(W, H, extra, p=None):
    if p:
        f1 = NAME.get(p.get("fz", "msz"), "马善政毛笔楷")
        f2 = NAME.get(p.get("sfz", "msz"), "马善政毛笔楷")
        m1 = (f"正文{f1}、落款{f2}（SIL OFL）；摹毛体笔意，为摹写示意，非手迹影印。")
    else:
        m1 = "字取马善政毛笔楷（OFL），摹毛体笔意；为摹写示意，非手迹影印。"
    m2 = "润泽说 道可道之毛诗证境 · " + extra
    fsz = min(14.5, (W - 100) / max(28, len(m1)) * 0.92)
    fsz2 = min(12.5, (W - 100) / max(24, len(m2)) * 0.92)
    return (f'<text x="{W-58}" y="{H-44}" font-size="{fsz:.1f}" text-anchor="end" fill="{GREY}" '
            f'font-family="Songti SC,Noto Serif CJK SC,serif">{esc(m1)}</text>'
            f'<text x="{W-58}" y="{H-24}" font-size="{fsz2:.1f}" text-anchor="end" fill="{GREY}" '
            f'font-family="Songti SC,Noto Serif CJK SC,serif">{esc(m2)}</text>')


# ---------------- 五种章法 ----------------

def tiao(p):
    """条幅：窄长三列（或按 pre 预分列），字大，无界格，列头参差，落款左下"""
    lines = p.get("lines", []); F = p["size"]; fz = p.get("fz", "msz"); sf = p.get("sfz", "msz"); step = F * p.get("st", 1.12); colw = F * p.get("cw", 1.54)
    cols = p.get("pre") or pack(lines, p.get("per") or max(9, math.ceil(sum(len(l) for l in lines) / 3) + 1))
    cols = [[ch for ch in c] if isinstance(c, str) else list(c) for c in cols]
    per = max(len(c) for c in cols)
    W = int(150 + (len(cols) + 1) * colw + 40)
    H = int(180 + per * step + F * 1.8) + 30
    rnd = random.Random(p["seed"])
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{PAPERS[0]}"/>',
         f'<rect x="40" y="46" width="{W-80}" height="{H-106}" fill="none" stroke="#CDC3AF" stroke-width="1"/>']
    y0 = 118 + F * 0.9
    for c, seg in enumerate(cols):
        x = 120 + (len(cols) - 1 - c) * colw + F * 0.7
        top = y0 + rnd.uniform(-10, 10)
        for i, ch in enumerate(seg):
            o.append(char(ch, x + rnd.uniform(-2.2, 2.2), top + i * step + rnd.uniform(-2.6, 2.6),
                          F * rnd.uniform(0.96, 1.05), op=rnd.uniform(0.87, 1.0), font=fz))
    o.append(title_block(p, W - 108, 92, F * 0.86, font=sf))
    o.append(sign_block(p, 92, H - 112 - sign_tall(p, F), F, font=sf, sfont=sf))
    fs = min(13.0, W / 50.0)
    f1 = NAME.get(fz, "马善政毛笔楷"); f2 = NAME.get(sf, "马善政毛笔楷")
    o.append(f'<text x="{W-46}" y="{H-52}" font-size="{fs:.1f}" text-anchor="end" fill="{GREY}" '
             f'font-family="Songti SC,Noto Serif CJK SC,serif">正文{f1}、落款{f2}（SIL OFL）</text>')
    o.append(f'<text x="{W-46}" y="{H-35}" font-size="{fs:.1f}" text-anchor="end" fill="{GREY}" '
             f'font-family="Songti SC,Noto Serif CJK SC,serif">摹毛体笔意，为摹写示意，非手迹影印</text>')
    o.append(f'<text x="{W-46}" y="{H-18}" font-size="{fs*0.92:.1f}" text-anchor="end" fill="{GREY}" '
             f'font-family="Songti SC,Noto Serif CJK SC,serif">润泽说 道可道之毛诗证境 · 条幅 {len(cols)}行 · 无界格</text>')
    o.append("</svg>")
    return "".join(o), W, H


def dou(p):
    """斗方：正方，乌丝栏界格，列齐，落款左列，白文印"""
    lines = p.get("lines", []); F = p["size"]; fz = p.get("fz", "msz"); sf = p.get("sfz", "msz"); step = F * 1.10; colw = F * p.get("cr", 1.45)
    cols = p.get("pre") or pack(lines, p.get("per", 10))
    cols = [[ch for ch in c] if isinstance(c, str) else list(c) for c in cols]
    per = max(len(c) for c in cols)
    mx, my = 108, 114
    W = int(mx * 2 + len(cols) * colw + F * 2.3)
    H = int(my * 2 + per * step + F * 1.8)
    rnd = random.Random(p["seed"] + 7)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         frame(W, H, PAPERS[1], "无")]
    rows = max(len(c) for c in cols)
    for c in range(len(cols) + 1):
        x = W - mx - c * colw
        o.append(f'<line x1="{x:.1f}" y1="{my-12}" x2="{x:.1f}" y2="{my+rows*step+16:.1f}" stroke="#D8CFBC" stroke-width="0.6"/>')
    o.append(f'<line x1="{mx-F*0.4:.1f}" y1="{my-12}" x2="{W-mx+F*0.55:.1f}" y2="{my-12}" stroke="#D8CFBC" stroke-width="0.8"/>')
    y0 = my + F * 0.92
    for c, seg in enumerate(cols):
        x = W - mx - (c + 1) * colw + (colw - F) / 2
        for i, ch in enumerate(seg):
            o.append(char(ch, x + rnd.uniform(-1.6, 1.6), y0 + i * step + rnd.uniform(-1.6, 1.6),
                          F * rnd.uniform(0.98, 1.02), op=rnd.uniform(0.9, 1.0), font=fz))
    o.append(title_block(p, W - mx + F * 0.04, my + F * 0.5, F * 0.78, font=sf))
    o.append(sign_block(p, mx + F * 0.2, H - 52 - sign_tall(p, F), F, "bai", font=sf, sfont=sf))
    o.append(note(W, H, f"斗方 · {len(cols)}行 · 乌丝栏 · 白文印" + (" · 草书连省，辨字以上方正文为准" if p.get("fz") == "mao" else ""), p))
    o.append("</svg>")
    return "".join(o), W, H


def heng(p):
    """手卷：横幅，整行微右倾，无界格，题在右端，落款左端横排双印"""
    lines = p.get("lines", []); F = p["size"]; fz = p.get("fz", "msz"); sf = p.get("sfz", "msz"); step = F * 1.08; colw = F * p.get("cr", 1.36)
    cols = p.get("pre") or pack(lines, p.get("per", 11))
    cols = [[ch for ch in c] if isinstance(c, str) else list(c) for c in cols]
    per = max(len(c) for c in cols)
    top = 92
    W = int(110 + (len(cols) + 1) * colw + F * 0.9)
    H = int(top + per * step + 158)
    rnd = random.Random(p["seed"] + 11)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         frame(W, H, PAPERS[2], "双框")]
    y0 = top + F * 0.95
    for c, seg in enumerate(cols):
        x = W - 92 - F * 1.20 - c * colw
        for i, ch in enumerate(seg):
            o.append(char(ch, x + rnd.uniform(-1.4, 1.4) - i * 1.7, y0 + i * step + rnd.uniform(-1.4, 1.4),
                          F * rnd.uniform(0.975, 1.02), rot=rnd.uniform(-0.7, 0.7), op=rnd.uniform(0.9, 1.0), font=fz))
    o.append(title_block(p, W - 74 - F * 0.56, top + F * 0.42, F * 0.54, font=sf))
    sx, yy = 92, H - 132
    for k, ch in enumerate(p["year"]):
        o.append(char(ch, sx + k * F * 0.42, yy, F * 0.34, op=0.9))
    o.append(seal(sx, yy + 20, F * 0.58, ["毛", "诗", "证", "境"], "zhu", sf))
    o.append(seal(sx + F * 0.74, yy + 20, F * 0.46, ["润", "泽", "摹", "本"], "bai", sf))
    o.append(note(W, H, f"手卷 · {len(cols)}行 · 行微右倾 · 朱白二印", p))
    o.append("</svg>")
    return "".join(o), W, H


def shan(p):
    """扇面：上弧展开，字沿半径由外向内心落，随列旋转"""
    cols = p.get("pre") or pack(p.get("lines", []), p.get("per", 7))
    n = len(cols); F = p["size"]; fz = p.get("fz", "msz"); sf = p.get("sfz", "msz")
    R, rin, span = 566.0, 208.0, p.get("span", 54.0)
    W, H = 1250, 812
    cx, cy = W / 2.0, H - 84
    rnd = random.Random(p["seed"] + 13)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{PAPERS[3]}"/>']
    po, pi = [], []
    for k in range(61):
        a = math.radians(-span + 2 * span * k / 60)
        po.append(f"{cx + R*math.sin(a):.1f} {cy - R*math.cos(a):.1f}")
        pi.append(f"{cx + rin*math.sin(a):.1f} {cy - rin*math.cos(a):.1f}")
    d = 'M ' + ' L '.join(pi) + ' L ' + ' L '.join(po[::-1]) + ' Z'
    o.append(f'<path d="{d}" fill="#FFFDF6" stroke="#B9AC93" stroke-width="1.6"/>')
    for k in range(1, n + 1):
        a = math.radians(-span + 2 * span * k / (n + 1))
        o.append(f'<line x1="{cx + rin*math.sin(a):.1f}" y1="{cy - rin*math.cos(a):.1f}" '
                 f'x2="{cx + (R-8)*math.sin(a):.1f}" y2="{cy - (R-8)*math.cos(a):.1f}" '
                 f'stroke="#E4DBC9" stroke-width="0.6"/>')
    maxlen = max(len(c) for c in cols)
    start = R - p.get("pad", 48)
    stepr = min(F * 1.07, (start - (rin + 20)) / max(1, maxlen - 1))
    gap = 2 * span / (n + 1)
    for c, seg in enumerate(cols):
        a_deg = span - gap * (c + 1)
        a = math.radians(a_deg)
        ux, uy = math.sin(a), -math.cos(a)
        for i, ch in enumerate(seg):
            r = start - i * stepr
            if r < rin + 12:
                break
            o.append(char(ch, cx + ux * r - F * 0.5 + rnd.uniform(-1.6, 1.6), cy + uy * r + F * 0.5 + rnd.uniform(-1.6, 1.6),
                          F * rnd.uniform(0.97, 1.03), rot=a_deg, op=rnd.uniform(0.9, 1.0), font=fz))
    # 题与款移出扇心：扇面环带内不落题，题款横排于扇外下方，朱印在最右
    o.append(f'<text x="72" y="{H-40}" font-size="17" fill="{INK}" '
             f'font-family="Songti SC,serif" letter-spacing="3">{esc(p["title"])}·{esc(p["sub"])}</text>')
    tw = len((p["title"] + "·" + p["sub"])) * 20 + 10
    o.append(f'<text x="{72 + tw}" y="{H-40}" font-size="15" fill="{GREY}" '
             f'font-family="Songti SC,serif" letter-spacing="2">{esc(p["year"])}</text>')
    o.append(seal(72 + tw + len(p["year"]) * 17 + 22, H - 62, 24, ["毛", "诗", "证", "境"], "zhu", sf))
    o.append(note(W, H, f"扇面 · {n}股 · 随半径落字 · 界格为折痕", p))
    o.append("</svg>")
    return "".join(o), W, H


def ce(p):
    """册页：小字密行，乌丝横栏，题在右上，落款左下，朱文印"""
    lines = p.get("lines", []); F = p["size"]; fz = p.get("fz", "msz"); sf = p.get("sfz", "msz"); step = F * p.get("st", 1.0); colw = F * p.get("cw", 1.16)
    per = p.get("per", 9)
    cols = p.get("pre") or pack(lines, per)
    per = max(len(c) for c in cols)
    mx, my = 112, 104
    W = int(mx * 2 + len(cols) * colw + F * 2.0)
    H = int(my * 2 + per * step + F * 1.9) + 30
    rnd = random.Random(p["seed"] + 17)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#F5F0E4"/>',
         f'<rect x="46" y="44" width="{W-92}" height="{H-118}" fill="none" stroke="#D2C8B4" stroke-width="0.9"/>']
    x1 = mx + F * 0.95
    xr = mx + F * 2.0 + (len(cols) - 1) * colw + F * 0.45
    xl = x1
    for r in range(per + 1):
        y = my + r * step
        o.append(f'<line x1="{xl:.1f}" y1="{y:.1f}" x2="{xr:.1f}" y2="{y:.1f}" stroke="#DED5C2" stroke-width="0.7"/>')
    y0 = my + F * 0.92
    for c, seg in enumerate(cols):
        x = mx + F * 2.0 + (len(cols) - 1 - c) * colw
        for i, ch in enumerate(seg):
            o.append(char(ch, x + rnd.uniform(-1.2, 1.2), y0 + i * step + rnd.uniform(-1.2, 1.2),
                          F * rnd.uniform(0.98, 1.03), op=rnd.uniform(0.88, 1.0), font=fz))
    o.append(f'<text x="{xr}" y="{my-F*0.36:.1f}" font-size="{F*0.40:.1f}" text-anchor="end" '
             f'fill="{INK}" font-family="Songti SC,serif" opacity="0.92">{esc(p["title"]+"·"+p["sub"])}</text>')
    o.append(sign_block(p, mx + F * 0.85, H - 96 - sign_tall(p, F), F, "zhu2", font=sf, sfont=sf))
    o.append(note(W, H, f"册页 · {len(cols)}行 · 乌丝横栏", p))
    o.append("</svg>")
    return "".join(o), W, H


METHOD = {"tiao": tiao, "dou": dou, "heng": heng, "shan": shan, "ce": ce}

POEMS = [
    dict(slug="gai-shi", style="tiao", title="七绝", sub="改诗赠父亲", year="一九一零年秋",
         size=78, seed=1910, fz="long", sfz="msz",
         lines=["孩儿立志出乡关", "学不成名誓不还", "埋骨何须桑梓地", "人生无处不青山"]),
    dict(slug="changsha", style="heng", title="沁园春", sub="长沙", year="一九二五年秋",
         size=62, per=11, seed=1925, fz="zhi", sfz="msz",
         lines=["独立寒秋", "湘江北去", "橘子洲头", "看万山红遍", "层林尽染", "漫江碧透", "百舸争流",
                "鹰击长空", "鱼翔浅底", "万类霜天竞自由", "怅寥廓", "问苍茫大地", "谁主沉浮",
                "携来百侣曾游", "忆往昔峥嵘岁月稠", "恰同学少年", "风华正茂", "书生意气", "挥斥方遒",
                "指点江山", "激扬文字", "粪土当年万户侯", "曾记否", "到中流击水", "浪遏飞舟"]),
    dict(slug="loushanguan", style="shan", title="忆秦娥", sub="娄山关", year="一九三五年二月",
         size=48, per=7, seed=1935, fz="msz", sfz="zhi",
         lines=["西风烈", "长空雁叫霜晨月", "霜晨月", "马蹄声碎", "喇叭声咽", "雄关漫道真如铁",
                "而今迈步从头越", "从头越", "苍山如海", "残阳如血"]),
    dict(slug="bieyou", style="dou", title="贺新郎", sub="别友", year="一九二三年冬",
         size=58, per=14, seed=1923, fz="mao", sfz="long",
         lines=["挥手从兹去", "更那堪凄然相向", "苦情重诉", "眼角眉梢都似恨", "热泪欲零还住",
                "知误会前番书语", "过眼滔滔云共雾", "算人间知己吾和汝", "人有病天知否",
                "今朝霜重东门路", "照横塘半天残月", "凄清如许", "汽笛一声肠已断", "从此天涯孤旅",
                "凭割断愁丝恨缕", "要似昆仑崩绝壁", "又恰像台风扫寰宇", "重比翼和云翥"]),
    dict(slug="qiushou", style="ce", title="西江月", sub="秋收起义", year="一九二七年九月",
         size=52, per=9, seed=1927, fz="xw", sfz="zhi",
         lines=["军叫工农革命", "旗号镰刀斧头", "修铜一带不停留", "便要平浏直进",
                "地主重重压迫", "农民个个同仇", "秋收时节暮云愁", "霹雳一声暴动"]),
    dict(slug="jinggangshan", style="tiao", title="西江月", sub="井冈山", year="一九二八年秋",
         size=72, per=13, seed=1928, fz="zhi", sfz="xw",
         lines=["山下旌旗在望", "山头鼓角相闻", "敌军围困万千重", "我自岿然不动",
                "早已森严壁垒", "更加众志成城", "黄洋界上炮声隆", "报道敌军宵遁"]),
    dict(slug="jiangguo", style="dou", title="清平乐", sub="蒋桂战争", year="一九二九年秋",
         size=60, per=8, seed=1929, fz="long", sfz="mao",
         lines=["风云突变", "军阀重开战", "洒向人间都是怨", "一枕黄粱再现",
                "红旗跃过汀江", "直下龙岩上杭", "收拾金瓯一片", "分田分地真忙"]),
    dict(slug="chongyang", style="heng", title="采桑子", sub="重阳", year="一九二九年十月",
         size=54, per=7, cr=1.72, seed=1029, fz="msz", sfz="zhi",
         lines=["人生易老天难老", "岁岁重阳", "今又重阳", "战地黄花分外香",
                "一年一度秋风劲", "不似春光", "胜似春光", "寥廓江天万里霜"]),
    dict(slug="yuandan", style="shan", title="如梦令", sub="元旦", year="一九三零年一月",
         size=46, per=7, seed=1930, fz="zhi", sfz="xw",
         lines=["宁化清流归化", "路隘林深苔滑", "今日向何方", "直指武夷山下",
                "山下山下", "风展红旗如画"]),
    dict(slug="guangchang", style="ce", title="减字木兰花", sub="广昌路上",
         year="一九三零年二月", size=54, per=8, seed=1302, fz="long", sfz="msz",
         lines=["漫天皆白", "雪里行军情更迫", "头上高山", "风卷红旗过大关",
                "此行何去", "赣江风雪迷漫处", "命令昨颁", "十万工农下吉安"]),
    dict(slug="tingzhou", style="tiao", title="蝶恋花", sub="从汀州向长沙", year="一九三零年七月",
         size=56, seed=7060, fz="msz", sfz="mao",
         pre=["六月天兵征腐恶万丈长缨要把鲲鹏缚", "赣水那边红一角偏师借重黄公略",
              "百万工农齐踊跃席卷江西直捣湘和鄂", "国际悲歌歌一曲狂飙为我从天落"]),
    dict(slug="wei1", style="dou", title="渔家傲", sub="反第一次大围剿", year="一九三一年春",
         size=50, seed=1931, fz="xw", sfz="long",
         pre=["万木霜天红烂漫", "天兵怒气冲霄汉", "雾满龙冈千嶂暗齐声唤", "前头捉了张辉瓒",
              "二十万军重入赣", "风烟滚滚来天半", "唤起工农千百万同心干", "不周山下红旗乱"]),
    dict(slug="wei2", style="heng", title="渔家傲", sub="反第二次大围剿", year="一九三一年夏",
         size=50, cr=1.86, seed=1932, fz="zhi", sfz="xw",
         pre=["白云山头云欲立", "白云山下呼声急", "枯木朽株齐努力", "枪林逼飞将军自重霄入",
              "七百里驱十五日", "赣水苍茫闽山碧", "横扫千军如卷席", "有人泣为营步步嗟何及"]),
    dict(slug="dabaidi", style="shan", title="菩萨蛮", sub="大柏地", year="一九三三年夏",
         size=30, span=60.0, seed=1933, fz="msz", sfz="long",
         pre=["赤橙黄绿青蓝紫", "谁持彩练当空舞", "雨后复斜阳", "关山阵阵苍",
              "当年鏖战急", "弹洞前村壁", "装点此关山", "今朝更好看"]),
    dict(slug="huichang", style="ce", title="清平乐", sub="会昌", year="一九三四年夏",
         size=48, cw=1.30, seed=1934, fz="zhi", sfz="mao",
         pre=["东方欲晓", "莫道君行早", "踏遍青山人未老", "风景这边独好",
              "会昌城外高峰", "颠连直接东溟", "战士指看南粤", "更加郁郁葱葱"]),
    dict(slug="shiliuziling", style="tiao", title="十六字令", sub="三首", year="一九三四至三五年长征途中",
         size=43, seed=1934, fz="mao", sfz="long",
         pre=["山快马加鞭未下鞍惊回首离天三尺三",
              "山倒海翻江卷巨澜奔腾急万马战犹酣",
              "山刺破青天锷未残天欲堕赖以拄其间"]),
    dict(slug="changzheng", style="heng", title="七律", sub="长征", year="一九三五年十月",
         size=46, cr=1.95, seed=1935, fz="long", sfz="xw",
         pre=["红军不怕远征难", "万水千山只等闲", "五岭逶迤腾细浪", "乌蒙磅礴走泥丸",
              "金沙水拍云崖暖", "大渡桥横铁索寒", "更喜岷山千里雪", "三军过后尽开颜"]),
    dict(slug="kunlun", style="dou", title="念奴娇", sub="昆仑", year="一九三五年十月",
         size=40, cr=1.32, seed=1935, fz="msz", sfz="zhi",
         pre=["横空出世莽昆仑阅尽人", "间春色飞起玉龙三百万", "搅得周天寒彻夏日消溶", "江河横溢人或为鱼鳖千",
              "秋功罪谁人曾与评说而", "今我谓昆仑不要这高不", "要这多雪安得倚天抽宝", "剑把汝裁为三截一截遗",
              "欧一截赠美一截还东国", "太平世界环球同此凉热"]),
    dict(slug="liupanshan", style="shan", title="清平乐", sub="六盘山", year="一九三五年十月",
         size=38, span=60.0, seed=1935, fz="long", sfz="xw",
         pre=["天高云淡", "望断南飞雁", "不到长城非好汉", "屈指行程二万",
              "六盘山上高峰", "红旗漫卷西风", "今日长缨在手", "何时缚住苍龙"]),
    dict(slug="qinyuanchun", style="ce", title="沁园春", sub="雪", year="一九三六年二月",
         size=29, per=12, seed=1936, fz="msz", sfz="xw",
         lines=["北国风光", "千里冰封", "万里雪飘", "望长城内外", "惟余莽莽", "大河上下", "顿失滔滔",
                "山舞银蛇", "原驰蜡象", "欲与天公试比高", "须晴日", "看红装素裹", "分外妖娆",
                "江山如此多娇", "引无数英雄竞折腰", "惜秦皇汉武", "略输文采", "唐宗宋祖", "稍逊风骚",
                "一代天骄", "成吉思汗", "只识弯弓射大雕", "俱往矣", "数风流人物", "还看今朝"]),
    dict(slug="zengdingling", style="tiao", title="临江仙", sub="赠丁玲", year="一九三六年十二月",
         size=58, seed=1936, fz="zhi", sfz="long",
         pre=["壁上红旗飘落照西风漫卷孤城","保安人物一时新洞中开宴会",
              "招待出牢人纤笔一枝谁与似","三千毛瑟精兵阵图开向陇山东",
              "昨天文小姐今日武将军"]),
    dict(slug="jiebao", style="heng", title="五律", sub="喜闻捷报", year="一九四七年中秋",
         size=50, per=5, cr=1.72, seed=1947, fz="long", sfz="msz",
         lines=["秋风度河上", "大野入苍穹", "佳令随人至", "明月傍云生",
                "故里鸿音绝", "妻儿信未通", "满宇频翘望", "凯歌奏边城"]),
    dict(slug="nanjing", style="shan", title="七律", sub="人民解放军占领南京", year="一九四九年四月",
         size=40, per=7, span=44, pad=64, seed=1949, fz="msz", sfz="zhi",
         lines=["钟山风雨起苍黄", "百万雄师过大江", "虎踞龙盘今胜昔", "天翻地覆慨而慷",
                "宜将剩勇追穷寇", "不可沽名学霸王", "天若有情天亦老", "人间正道是沧桑"]),
    dict(slug="liuyazi", style="dou", title="七律", sub="和柳亚子先生", year="一九四九年四月廿九",
         size=50, per=7, cr=1.5, seed=1949, fz="xw", sfz="long",
         lines=["饮茶粤海未能忘", "索句渝州叶正黄", "三十一年还旧国", "落花时节读华章",
                "牢骚太盛防肠断", "风物长宜放眼量", "莫道昆明池水浅", "观鱼胜过富春江"]),
    dict(slug="huanxisha", style="tiao", title="浣溪沙", sub="和柳亚子先生", year="一九五零年十月",
         size=54, seed=1950, st=1.62, cw=2.55, fz="mao", sfz="xw",
         pre=["长夜难明赤县天百年魔怪舞翩跹",
              "人民五亿不团圆一唱雄鸡天下白",
              "万方乐奏有于阗诗人兴会更无前"]),
    dict(slug="huanxisha2", style="heng", title="浣溪沙", sub="和柳亚子先生 其二", year="一九五零年十一月",
         size=54, per=7, cr=1.95, seed=1950, fz="zhi", sfz="msz",
         lines=["颜斶齐王各命前", "多年矛盾廓无边", "而今一扫纪新元",
                "最喜诗人高唱至", "正和前线捷音联", "妙香山上战旗妍"]),
    dict(slug="beidaihe", style="shan", title="浪淘沙", sub="北戴河", year="一九五四年夏",
         size=37, per=7, span=47, pad=54, seed=1954, fz="long", sfz="xw",
         lines=["大雨落幽燕", "白浪滔天", "秦皇岛外打鱼船", "一片汪洋都不见",
                "知向谁边", "往事越千年", "魏武挥鞭", "东临碣石有遗篇",
                "萧瑟秋风今又是", "换了人间"]),
    dict(slug="shaoshan", style="ce", title="七律", sub="到韶山", year="一九五九年六月",
         size=32, per=7, seed=1959, fz="msz", sfz="zhi",
         lines=["别梦依稀咒逝川", "故园三十二年前", "红旗卷起农奴戟", "黑手高悬霸主鞭",
                "为有牺牲多壮志", "敢教日月换新天", "喜看稻菽千重浪", "遍地英雄下夕烟"]),
    dict(slug="lushan", style="dou", title="七律", sub="登庐山", year="一九五九年七月一日",
         size=50, per=7, cr=1.55, seed=1959, fz="long", sfz="msz",
         lines=["一山飞峙大江边", "跃上葱茏四百旋", "冷眼向洋看世界", "热风吹雨洒江天",
                "云横九派浮黄鹤", "浪下三吴起白烟", "陶令不知何处去", "桃花源里可耕田"]),
    dict(slug="nvminbing", style="shan", title="七绝", sub="为女民兵题照", year="一九六一年二月",
         size=47, per=7, span=33, pad=74, seed=1961, fz="zhi", sfz="xw",
         lines=["飒爽英姿五尺枪", "曙光初照演兵场", "中华儿女多奇志", "不爱红装爱武装"]),
    dict(slug="dayouren", style="ce", title="七律", sub="答友人", year="一九六一年",
         size=32, per=7, seed=1961, fz="zhi", sfz="xw",
         lines=["九嶷山上白云飞", "帝子乘风下翠微", "斑竹一枝千滴泪", "红霞万朵百重衣",
                "洞庭波涌连天雪", "长岛人歌动地诗", "我欲因之梦寥廓", "芙蓉国里尽朝晖"]),
    dict(slug="youyong", style="tiao", title="水调歌头", sub="游泳", year="一九五六年六月",
         size=44, seed=1956, st=1.32, cw=2.05, fz="long", sfz="mao",
         pre=["才饮长沙水又食武昌鱼", "万里长江横渡极目楚天舒", "不管风吹浪打胜似闲庭信步",
              "今日得宽余子在川上曰", "逝者如斯夫风樯动龟蛇静", "起宏图一桥飞架南北",
              "天堑变通途更立西江石壁", "截断巫山云雨高峡出平湖", "神女应无恙当惊世界殊"]),
    dict(slug="dalishuyi", style="heng", title="蝶恋花", sub="答李淑一", year="一九五七年五月",
         size=54, cr=1.92, seed=1957, fz="xw", sfz="msz",
         pre=["我失骄杨君失柳", "杨柳轻飏直上重霄九", "问讯吴刚何所有", "吴刚捧出桂花酒",
              "寂寞嫦娥舒广袖", "万里长空且为忠魂舞", "忽报人间曾伏虎", "泪飞顿作倾盆雨"]),
    dict(slug="zhejiang", style="dou", title="看山·五云山·观潮", sub="杭州三首", year="一九五五·一九五七",
         size=44, cr=1.58, seed=1955, fz="zhi", sfz="msz",
         pre=["三上北高峰杭州一望空", "飞凤亭边树桃花岭上风", "热来寻扇子冷去对美人", "一片飘飘下欢迎有晚鹰",
              "五云山上五云飞远接群峰", "近拂衣若问杭州何处好", "此中听得野莺啼",
              "千里波涛滚滚来雪花飞", "向钓鱼台人山纷赞阵容", "阔铁马从容杀敌回"]),
    dict(slug="songwenshen", style="ce", title="七律二首", sub="送瘟神", year="一九五八年七月",
         size=34, cw=1.5, st=1.52, seed=1958, fz="xw", sfz="mao",
         pre=["绿水青山枉自多", "华佗无奈小虫何", "千村薜荔人遗矢", "万户萧疏鬼唱歌",
              "坐地日行八万里", "巡天遥看一千河", "牛郎欲问瘟神事", "一样悲欢逐逝波",
              "春风杨柳万千条", "六亿神州尽舜尧", "红雨随心翻作浪", "青山着意化为桥",
              "天连五岭银锄落", "地动三河铁臂摇", "借问瘟君欲何往", "纸船明烛照天烧"]),
    dict(slug="xianrendong", style="shan", title="七绝", sub="题仙人洞照", year="一九六一年九月",
         size=36, per=7, span=33, pad=74, seed=1961, fz="xw", sfz="mao",
         lines=["暮色苍茫看劲松", "乱云飞渡仍从容", "天生一个仙人洞", "无限风光在险峰"]),
    dict(slug="heguomoruo", style="tiao", title="七律", sub="和郭沫若同志", year="一九六一年十一月",
         size=46, st=1.26, cw=1.62, seed=1961, fz="mao", sfz="msz",
         pre=["一从大地起风雷", "便有精生白骨堆", "僧是愚氓犹可训", "妖为鬼蜮必成灾",
              "金猴奋起千钧棒", "玉宇澄清万里埃", "今日欢呼孙大圣", "只缘妖雾又重来"]),
    dict(slug="yongmei", style="heng", title="卜算子", sub="咏梅", year="一九六一年十二月",
         size=52, cr=1.86, seed=1961, fz="msz", sfz="mao",
         pre=["风雨送春归", "飞雪迎春到", "已是悬崖百丈冰", "犹有花枝俏",
              "俏也不争春", "只把春来报", "待到山花烂漫时", "她在丛中笑"]),
    dict(slug="manjianghong", style="tiao", title="满江红", sub="和郭沫若同志", year="一九六三年一月",
         size=38, st=1.16, cw=1.56, seed=1963, fz="msz", sfz="long",
         pre=["小小寰球有几个苍蝇碰壁", "嗡嗡叫几声凄厉几声抽泣", "蚂蚁缘槐夸大国", "蚍蜉撼树谈何易",
              "正西风落叶下长安飞鸣镝", "多少事从来急天地转光阴迫", "一万年太久只争朝夕",
              "四海翻腾云水怒五洲震荡风雷激", "要扫除一切害人虫全无敌"]),
    dict(slug="dushi", style="ce", title="贺新郎", sub="读史", year="一九六四年春",
         size=30, cw=1.5, st=1.56, seed=1964, fz="long", sfz="mao",
         pre=["人猿相揖别", "只几个石头磨过", "小儿时节", "铜铁炉中翻火焰", "为问何时猜得", "不过几千寒热",
              "人世难逢开口笑", "上疆场彼此弯弓月", "流遍了郊原血", "一篇读罢头飞雪", "但记得斑斑点点",
              "几行陈迹", "五帝三皇神圣事", "骗了无涯过客", "有多少风流人物", "盗跖庄蹻流誉后",
              "更陈王奋起挥黄钺", "歌未竟东方白"]),
    dict(slug="jinggangshan2", style="dou", title="水调歌头", sub="重上井冈山", year="一九六五年五月",
         size=40, st=1.2, cw=1.6, seed=1965, fz="zhi", sfz="long",
         pre=["久有凌云志", "重上井冈山", "千里来寻故地", "旧貌变新颜", "到处莺歌燕舞", "更有潺潺流水",
              "高路入云端", "过了黄洋界险处不须看", "风雷动旌旗奋是人寰", "三十八年过去弹指一挥间",
              "可上九天揽月可下五洋捉鳖", "谈笑凯歌还世上无难事只要肯登攀"]),
    dict(slug="yichangtao", style="ce", title="五古", sub="挽易昌陶", year="一九一五年六月",
         size=26, cw=1.35, st=1.4, seed=1915, fz="mao", sfz="msz",
         pre=["去去思君深思君君不来", "愁杀芳年友悲叹有余哀", "衡阳雁声彻湘滨春溜回", "感物念所欢踯躅南城隈",
              "城隈草萋萋涔泪侵双题", "采采余孤景日落衡云西", "方期沆瀁游零落匪所思", "永诀从今始午夜惊鸣鸡",
              "鸣鸡一声唱汗漫东皋上", "冉冉望君来握手珠眶涨", "关山蹇骥足飞飙拂灵帐", "我怀郁如焚放歌倚列嶂",
              "列嶂青且茜愿言试长剑", "东海有岛夷北山尽仇怨", "荡涤谁氏子安得辞浮贱", "子期竟早亡牙琴从此绝",
              "琴绝最伤情朱华春不荣", "后来有千日谁与共平生", "望灵荐杯酒惨淡看铭旌", "惆怅中何寄江天水一泓"]),
    dict(slug="songzongyu", style="tiao", title="七律", sub="送纵宇一郎东行", year="一九一八年四月",
         size=36, st=1.16, cw=1.55, seed=1918, fz="zhi", sfz="msz",
         pre=["云开衡岳积阴止天马凤凰春树里", "年少峥嵘屈贾才山川奇气曾钟此", "君行吾为发浩歌鲲鹏击浪从兹始",
              "洞庭湘水涨连天艨艟巨舰直东指", "无端散出一天愁幸被东风吹万里", "丈夫何事足萦怀要将宇宙看稊米",
              "沧海横流安足虑世事纷纭从君理", "管却自家身与心胸中日月常新美", "名世于今五百年诸公碌碌皆余子",
              "平浪宫前友谊多崇明对马衣带水", "东瀛濯剑有书还我返自崖君去矣"]),
    dict(slug="fendou", style="tiao", title="四言诗", sub="奋斗", year="一九一七至一九一八年",
         size=86, st=1.24, cw=1.92, seed=1917, fz="mao", sfz="xw",
         pre=["与天奋斗其乐无穷", "与地奋斗其乐无穷", "与人奋斗其乐无穷"]),
    dict(slug="huanghelou", style="heng", title="菩萨蛮", sub="黄鹤楼", year="一九二七年春",
         size=52, cr=1.9, seed=1927, fz="long", sfz="mao",
         pre=["茫茫九派流中国", "沉沉一线穿南北", "烟雨莽苍苍", "龟蛇锁大江",
              "黄鹤知何去", "剩有游人处", "把酒酹滔滔", "心潮逐浪高"]),
    dict(slug="niannujiao", style="dou", title="念奴娇", sub="井冈山", year="一九六五年五月",
         size=40, st=1.18, cw=1.62, seed=1965, fz="msz", sfz="mao",
         pre=["参天万木千百里", "飞上南天奇岳", "故地重来何所见", "多了楼台亭阁", "五井碑前黄洋界上",
              "车子飞如跃", "江山如画", "古代曾云海绿", "弹指三十八年", "人间变了似天渊翻覆",
              "犹记当时烽火里", "九死一生如昨", "独有豪情天际悬明月", "风雷磅礴", "一声鸡唱",
              "万怪烟消云落"]),
    dict(slug="yousuosi", style="ce", title="七律", sub="有所思", year="一九六六年六月",
         size=54, cw=1.5, st=1.5, seed=1966, fz="zhi", sfz="long",
         pre=["正是神都有事时", "又来南国踏芳枝", "青松怒向苍天发", "败叶纷随碧水驰",
              "一阵风雷惊世界", "满街红绿走旌旗", "凭阑静听潇潇雨", "故国人民有所思"]),
    dict(slug="fengjianlun", style="ce", title="七律", sub="读封建论呈郭老", year="一九七三年八月",
         size=52, cw=1.5, st=1.52, seed=1973, fz="mao", sfz="xw",
         pre=["劝君少骂秦始皇", "焚坑事业要商量", "祖龙魂死秦犹在", "孔学名高实秕糠",
              "百代都行秦政法", "十批不是好文章", "熟读唐人封建论", "莫从子厚返文王"]),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for p in POEMS:
        svg, W, H = METHOD[p["style"]](p)
        open(os.path.join(OUT, p["slug"] + ".svg"), "w", encoding="utf-8").write(svg)
        print(f'{p["slug"]}: {p["style"]} {W}x{H} {len(svg)//1024}KB')


if __name__ == "__main__":
    main()
