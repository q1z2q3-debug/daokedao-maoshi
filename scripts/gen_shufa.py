#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成毛诗证境·书法幅 SVG（自包含：字体子集 base64 内嵌，零外链）

字取 Google Fonts 之 Ma Shan Zheng（马善政毛笔楷，OFL），竖排右起、系年落款、朱印。
诚实标注：为摹写，非手迹影印。
"""
import math, os, random
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets/fonts/MaShanZheng.ttf")
FONT_OBJ = TTFont(FONT)
OUT = os.path.join(ROOT, "docs/shufa")

PAPER = "#F6F2E8"
INK = "#1B1A18"
RED = "#9A3F31"

POEMS = [
    dict(slug="gai-shi", title="七绝", sub="改诗赠父亲", year="一九一零年秋", size=104, seed=1910,
         per=7, lines=["孩儿立志出乡关", "学不成名誓不还", "埋骨何须桑梓地", "人生无处不青山"]),
    dict(slug="changsha", title="沁园春", sub="长沙", year="一九二五年秋", size=70, seed=1925,
         per=10, lines=["独立寒秋", "湘江北去", "橘子洲头", "看万山红遍", "层林尽染", "漫江碧透", "百舸争流",
                "鹰击长空", "鱼翔浅底", "万类霜天竞自由", "怅寥廓", "问苍茫大地", "谁主沉浮",
                "携来百侣曾游", "忆往昔峥嵘岁月稠", "恰同学少年", "风华正茂", "书生意气", "挥斥方遒",
                "指点江山", "激扬文字", "粪土当年万户侯", "曾记否", "到中流击水", "浪遏飞舟"]),
    dict(slug="loushanguan", title="忆秦娥", sub="娄山关", year="一九三五年二月", size=84, seed=1935,
         per=8, lines=["西风烈", "长空雁叫霜晨月", "霜晨月", "马蹄声碎", "喇叭声咽", "雄关漫道真如铁",
                "而今迈步从头越", "从头越", "苍山如海", "残阳如血"]),
]


def pack(lines, per):
    cols, cur = [], ""
    for ln in lines:
        if cur and len(cur) + len(ln) > per:
            cols.append(cur); cur = ""
        if len(ln) > per:
            for i in range(0, len(ln), per):
                cols.append(ln[i:i + per])
            continue
        cur += ln
    if cur:
        cols.append(cur)
    return cols


GLYPH_CACHE = {}


def gly(ch):
    """返回字形的 SVG path 数据（1000 upem，基线在 0）。"""
    if ch in GLYPH_CACHE:
        return GLYPH_CACHE[ch]
    gs = FONT_OBJ.getGlyphSet()
    name = FONT_OBJ.getBestCmap().get(ord(ch))
    if not name:
        GLYPH_CACHE[ch] = None
        return None
    pen = SVGPathPen(gs)
    gs[name].draw(pen)
    GLYPH_CACHE[ch] = pen.getCommands()
    return GLYPH_CACHE[ch]


def char_path(ch, x, y, size, ink=INK, op=1.0):
    """在 (x,y) 处放一个字（y 为基线），size 为字号像素。"""
    d = gly(ch)
    if not d:
        return ""
    k = size / 1000.0
    return ('<path d="%s" transform="matrix(%.3f 0 0 %.3f %.2f %.2f)" fill="%s" opacity="%.2f"/>'
            % (d, k, -k, x, y, ink, op))


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def build(p):
    coltext = pack(p["lines"], p.get("per", 8))
    ncols = len(coltext)
    per = max(len(c) for c in coltext)
    F = p["size"]
    step = F * 1.06
    colw = F * 1.42
    rnd = random.Random(p["seed"])

    mx, my = 108, 122      # 边
    title_w = F * 0.95
    sign_w = F * 1.15
    W = int(mx * 2 + ncols * colw + title_w + sign_w)
    H = int(my * 2 + per * step + F * 1.5)

    out = []
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(p["title"]+"·"+p["sub"])} 书法幅">')
    # 纸
    out.append(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
    out.append(f'<rect x="{mx-42}" y="{my-56}" width="{W-2*(mx-42)}" height="{H-2*(my-56)}" fill="none" stroke="#C9BFAB" stroke-width="1"/>')
    out.append(f'<rect x="{mx-36}" y="{my-50}" width="{W-2*(mx-36)}" height="{H-2*(my-50)}" fill="none" stroke="#D9D0BE" stroke-width="0.6"/>')

    y0 = my + F * 0.98

    # 题：右上，小字竖排
    tx = W - mx - title_w * 0.55
    for i, ch in enumerate(p["title"]):
        out.append(char_path(ch, tx, y0 + i * F * 0.62, F * 0.56, op=0.95))

    # 副题：题下小字
    ty = y0 + len(p["title"]) * F * 0.62 + F * 0.50
    for i, ch in enumerate(p["sub"]):
        out.append(char_path(ch, tx + F * 0.06, ty + i * F * 0.50, F * 0.40, op=0.92))

    # 正文：右起竖排
    for c, seg in enumerate(coltext):
        x = W - mx - title_w - colw * 0.6 - c * colw
        for i, ch in enumerate(seg):
            yy = y0 + i * step
            jx = rnd.uniform(-1.6, 1.6)
            jy = rnd.uniform(-2.2, 2.2)
            fs = F * rnd.uniform(0.975, 1.03)
            out.append(char_path(ch, x + jx, yy + jy, fs, op=rnd.uniform(0.90, 1.0)))

    # 落款：最左，系年 + 朱印
    sx = mx + sign_w * 0.35
    yy = my + F * 1.0
    for ch in p["year"]:
        out.append(char_path(ch, sx, yy, F * 0.40, op=0.92))
        yy += F * 0.46

    sy = yy + F * 0.30
    ss = F * 0.90
    out.append(f'<g stroke="{RED}" fill="none" stroke-width="2.2"><rect x="{sx-ss*0.22:.1f}" y="{sy:.1f}" width="{ss:.1f}" height="{ss:.1f}"/></g>')
    quad = ["毛", "诗", "证", "境"]
    k = ss / 2
    sz = F * 0.27
    for i, ch in enumerate(quad):
        cx = sx - ss * 0.22 + k * (i % 2) + k * 0.5
        cy = sy + k * (i // 2) + k * 0.5
        out.append(char_path(ch, cx - sz * 0.5, cy + sz * 0.33, sz, ink=RED, op=1.0))

    # 说明：底右
    note = "字取马善政毛笔楷（OFL），加右倾行气摹毛体笔意；为摹写示意，非手迹影印。"
    out.append(f'<text x="{W-mx}" y="{H-46}" font-size="15" text-anchor="end" fill="#6B6357" font-family="Songti SC,Noto Serif CJK SC,serif">{esc(note)}</text>')
    out.append(f'<text x="{W-mx}" y="{H-26}" font-size="13" text-anchor="end" fill="#6B6357" font-family="Songti SC,Noto Serif CJK SC,serif">润泽说 道可道之毛诗证境 · 书法幅 · 标点为读者所加，幅中不录</text>')
    out.append("</svg>")
    return "\n".join(out), W, H


def main():
    os.makedirs(OUT, exist_ok=True)
    for p in POEMS:
        svg, W, H = build(p)
        path = os.path.join(OUT, p["slug"] + ".svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"{p['slug']}: {W}x{H}  {len(svg)//1024} KB")


if __name__ == "__main__":
    main()
