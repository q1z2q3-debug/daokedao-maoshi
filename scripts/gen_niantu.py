#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「境—诗—年」七卷长卷图（SVG，单文件自包含）
数据来源：docs/juanN-*.html（正编各章 h1 题名 + sub 系年）与 docs/fu6-guangmu.html（宽口径各目）
"""
import re, glob, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')

CN = {'〇':0,'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}

def cn_year(t):
    """把「一九一〇」「一九三四」等四位中文数字年转 int"""
    m = re.search(r'([〇零一二三四五六七八九]{4})', t)
    if not m: return None
    return int(''.join(str(CN[c]) for c in m.group(1)))

VOLS = {
 '1': dict(name='卷一　少年', span='一九〇一—一九一八', line='诗未成体，气已成骨。',
   marks=[(1910,'离家求学'),(1915,'新文化运动'),(1918,'新民学会')]),
 '2': dict(name='卷二　立身', span='一九一七—一九二七', line='从「谁主沉浮」到「心潮逐浪高」。',
   marks=[(1921,'建党'),(1925,'五卅'),(1927,'大革命失败')]),
 '3': dict(name='卷三　起兵', span='一九二三—一九三四', line='十年山战，词牌换了行军号。',
   marks=[(1927,'秋收起义'),(1928,'井冈山'),(1931,'苏维埃成立'),(1934,'长征出发')]),
 '4': dict(name='卷四　长征', span='一九三四—一九三五', line='山、关、江、雪，句句是路。',
   marks=[(1934,'长征出发'),(1935,'遵义会议·到陕北')]),
 '5': dict(name='卷五　天下', span='一九三六—一九四九', line='从问天下，到定天下。',
   marks=[(1936,'西安事变'),(1945,'抗战胜利'),(1949,'建国')]),
 '6': dict(name='卷六　建设', span='一九五〇—一九六三', line='一水一桥一瘟神，颂与刺并在。',
   marks=[(1950,'抗美援朝'),(1956,'社会主义改造'),(1958,'大跃进'),(1960,'困难时期')]),
 '7': dict(name='卷七　晚年', span='一九六四—一九七三', line='收束处不在豪言，在一句「有所思」。',
   marks=[(1966,'文革发动'),(1969,'九大'),(1973,'十大')]),
}

def load_pages():
    out = {}
    for f in sorted(glob.glob(os.path.join(DOCS, 'juan*.html'))):
        s = open(f, encoding='utf-8').read()
        vol = re.search(r'juan(\d)-', os.path.basename(f)).group(1)
        h1 = re.search(r'<h1>(.*?)</h1>', s).group(1).strip()
        m = re.search(r'<div class="sub">(.*?)</div>', s, re.S) or re.search(r'<p class="sub">(.*?)</p>', s, re.S)
        sub = m.group(1) if m else ''
        sub = re.sub('<[^>]+>', '', sub).strip()
        y = cn_year(sub)
        if y is None: continue
        out.setdefault(vol, []).append((y, h1, sub))
    return out

def load_wide():
    s = open(os.path.join(DOCS, 'fu6-guangmu.html'), encoding='utf-8').read()
    items = []
    for blk in re.findall(r'<p class="it">(.*?)</p>', s):
        d = re.search(r'<span class="d">(.*?)</span>', blk)
        t = re.search(r'<span class="t">(.*?)</span>', blk)
        r = re.search(r'<span class="r[^"]*">(.*?)</span>', blk)
        if not (d and t and r): continue
        yy = re.search(r'(\d{4})', d.group(1))
        if not yy: continue
        items.append((int(yy.group(1)), re.sub('<[^>]+>', '', t.group(1)).strip(), r.group(1).strip()))
    return items

def esc(t):
    return t.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

def build(vol, pages, wide):
    W, H = 2360, 880
    x0, x1 = 170, 2180
    years = [p[0] for p in pages]
    lo, hi = min(years), max(years)
    if hi - lo < 3: hi = lo + 3
    def X(y, frac=0.0):
        return x0 + (x1 - x0) * ((y - lo + frac) / (hi - lo))
    F = '"Noto Serif CJK SC","Source Han Serif SC","Songti SC",serif'
    axis = 566
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    o.append('<style>text{font-family:' + F + ';fill:#25211D}</style>')
    o.append(f'<rect width="{W}" height="{H}" fill="#F7F4EE"/>')
    o.append(f'<rect x="40" y="36" width="{W-80}" height="{H-72}" fill="none" stroke="#D6CEBE" stroke-width="1"/>')
    o.append(f'<rect x="52" y="48" width="{W-104}" height="{H-96}" fill="none" stroke="#D6CEBE" stroke-width="1.4"/>')
    o.append(f'<text x="80" y="100" font-size="16.5" letter-spacing="5" fill="#5A5348">润泽说　道可道之毛诗证境</text>')
    o.append(f'<text x="80" y="158" font-size="35" letter-spacing="4">{esc(VOLS[vol]["name"])}　境 · 诗 · 年</text>')
    o.append(f'<text x="80" y="196" font-size="14" letter-spacing="3" fill="#5A5348">{VOLS[vol]["span"]}　·　正编{len(pages)}章为实点，宽口径同年他作为淡点</text>')

    # 境带：时代之事，标于轴上方
    o.append(f'<line x1="{x0-60}" y1="338" x2="{x1+90}" y2="338" stroke="#C9BFA9" stroke-width="1"/>')
    o.append(f'<text x="{x0-60}" y="332" font-size="13" letter-spacing="6" fill="#994433" text-anchor="start">境</text>')
    used = {}
    for (y, txt) in VOLS[vol]['marks']:
        if y < lo: yy = lo
        elif y > hi: yy = hi
        else: yy = y
        xx = X(yy)
        k = used.get(int(xx)//150, 0); used[int(xx)//150] = k + 1
        ty = 300 - (k % 2) * 24
        o.append(f'<line x1="{xx:.1f}" y1="{ty+8}" x2="{xx:.1f}" y2="{axis}" stroke="#C9BFA9" stroke-width=".8" stroke-dasharray="3 4" opacity=".75"/>')
        o.append(f'<text x="{xx+7:.1f}" y="{ty}" font-size="15" letter-spacing="1.5" fill="#7A5A46">{esc(txt)}</text>')

    # 密度带：按年计数，色深即多
    cnt = {}
    for (y, t, sub) in pages: cnt[y] = cnt.get(y, 0) + 1
    for (y, t, r) in wide: cnt[y] = cnt.get(y, 0) + 1
    by, bh = 406, 30
    step = (x1 - x0) / (hi - lo)
    o.append(f'<text x="{x0-60}" y="{by+bh/2+5}" font-size="13" letter-spacing="6" fill="#994433" text-anchor="start">数</text>')
    for y in range(lo, hi + 1):
        c = cnt.get(y, 0)
        a = min(0.07 + 0.11 * c, 0.62)
        xx = X(y)
        o.append(f'<rect x="{xx:.1f}" y="{by}" width="{step:.1f}" height="{bh}" fill="#994433" opacity="{a:.2f}"/>')
    o.append(f'<line x1="{x0-60}" y1="{by}" x2="{x1+90}" y2="{by}" stroke="#D6CEBE" stroke-width=".8"/>')
    o.append(f'<line x1="{x0-60}" y1="{by+bh}" x2="{x1+90}" y2="{by+bh}" stroke="#D6CEBE" stroke-width=".8"/>')
    o.append(f'<text x="{x0-60}" y="{by+bh+20}" font-size="11.4" letter-spacing="1" fill="#8A7A66">色深为是年诗作之数（正编＋他作合计），深者多，浅者寡</text>')

    # 轴
    o.append(f'<line x1="{x0-60}" y1="{axis}" x2="{x1+90}" y2="{axis}" stroke="#994433" stroke-width="1.8"/>')
    o.append(f'<text x="{x0-60}" y="{axis+52}" font-size="13" letter-spacing="6" fill="#994433" text-anchor="start">诗</text>')
    for y in range(lo, hi + 1):
        xx = X(y); big = (y % 5 == 0)
        o.append(f'<line x1="{xx:.1f}" y1="{axis}" x2="{xx:.1f}" y2="{axis + (14 if big else 7)}" stroke="#5A5348" stroke-width="{1 if big else .6}" opacity=".65"/>')
        if big or y in (lo, hi):
            anch = 'middle'; ox = 0
            if y == lo: anch, ox = 'start', 15
            elif y == hi: anch, ox = 'end', -20
            o.append(f'<text x="{xx + ox:.1f}" y="{axis + 38}" font-size="12.5" fill="#5A5348" text-anchor="{anch}">{y}</text>')

    # 正编：点＋序号；题名归入图下清单，避免长题压字
    ordered = sorted(pages, key=lambda z: z[0])
    lastx = -999
    lvl = 0
    for i, (y, t, sub) in enumerate(ordered, 1):
        xx = X(y)
        if xx - lastx < 46: lvl = 1 - lvl
        else: lvl = 0
        lastx = xx
        o.append(f'<circle cx="{xx:.1f}" cy="{axis}" r="7.2" fill="#994433"/>')
        o.append(f'<text x="{xx:.1f}" y="{axis-19-lvl*17}" font-size="13.5" fill="#994433" text-anchor="middle">{i}</text>')

    # 淡点：只落点，不标字（名目在附编之六）
    for i, (y, t, r) in enumerate(wide):
        if y < lo or y > hi: continue
        fr = (0.16, 0.5, 0.84)[i % 3]
        xx = X(y, fr)
        ly = axis + 24 + (i % 2) * 12
        o.append(f'<line x1="{xx:.1f}" y1="{axis+5}" x2="{xx:.1f}" y2="{ly-4}" stroke="#8B8A80" stroke-width=".6" opacity=".5"/>')
        o.append(f'<circle cx="{xx:.1f}" cy="{ly}" r="3.0" fill="#8B8A80" opacity=".8"/>')

    # 清单：按项数分行
    items = [f'{i}　{t}（{y}）' for i, (y, t, sub) in enumerate(ordered, 1)]
    rows = 1 if len(items) <= 6 else (2 if len(items) <= 12 else 3)
    per = math.ceil(len(items) / rows)
    base = H - 142 - rows * 28
    for r in range(rows):
        seg = items[r*per:(r+1)*per]
        if seg:
            o.append(f'<text x="80" y="{base + r*28}" font-size="12.4" letter-spacing=".6" fill="#3A342C">{esc("　".join(seg))}</text>')
    # 判语与图例
    o.append(f'<text x="80" y="{H-92}" font-size="23" letter-spacing="2.4" fill="#994433">{VOLS[vol]["line"]}</text>')
    o.append(f'<text x="80" y="{H-56}" font-size="12.3" letter-spacing="2" fill="#5A5348">红点＝正编各章（序号即下方清单）　灰点＝宽口径同年他作（名目见附编之六·广目系年）　纵虚线＝时代之事（境）　·　v0.53.0　按年落点示意</text>')
    o.append('</svg>')
    return '\n'.join(o)

def main():
    pages = load_pages(); wide = load_wide()
    for vol in sorted(pages):
        print(vol, len(pages[vol]), [p[0] for p in pages[vol]])
    os.makedirs(os.path.join(DOCS, 'nian'), exist_ok=True)
    for vol in sorted(pages):
        svg = build(vol, pages[vol], wide)
        out = os.path.join(DOCS, 'nian', f'juan{vol}.svg')
        open(out, 'w', encoding='utf-8').write(svg)
        print('wrote', out, len(svg))

if __name__ == '__main__':
    main()
