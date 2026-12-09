#!/usr/bin/env python3
"""하우머치노트 대표 이미지(1200x675) - 2026-12 개편 틀.
글 JSON만 읽어서 만든다: 제목(title) + 한눈에 보기 첫 줄(summary[0]).
  python3 tools/thumb2.py slug [slug ...]      # 지정한 글만
  python3 tools/thumb2.py --all                # 전체
글 JSON에 "thumb": {"row": 1} 을 넣으면 summary의 그 줄을 쓰고,
"thumb": {"label": "...", "num": "..."} 을 넣으면 그 문구를 그대로 쓴다.
"""
import glob, json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 675
BLUE, DEEP, INK, SUB, WHITE, SOFT = (43, 91, 255), (31, 71, 214), (16, 24, 43), (86, 96, 121), (255, 255, 255), (227, 234, 255)
BLACK = glob.glob('/usr/share/fonts/**/NotoSansCJK-Black.ttc', recursive=True)[0]
BOLD = (glob.glob('/usr/share/fonts/**/NotoSansCJK-Bold.ttc', recursive=True) or [BLACK])[0]
MED = (glob.glob('/usr/share/fonts/**/NotoSansCJK-Medium.ttc', recursive=True) or [BOLD])[0]
cfg = json.load(open(os.path.join(ROOT, 'data/config.json'), encoding='utf-8'))
CATN = {c['id']: c['name'] for c in cfg.get('blog_categories', [])}


def F(size, path=BLACK):
    return ImageFont.truetype(path, size, index=1)  # index 1 = KR


def wrap(d, text, font, maxw):
    lines, cur = [], ''
    for w in text.split(' '):
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def clean_num(v):
    v = re.split(r'\s*\(', v)[0]
    v = v.split(', ')[0]
    return v.strip()


def pick(p):
    t = p.get('thumb', {})
    if t.get('num'):
        return t.get('label', ''), t['num']
    row = p['summary'][t.get('row', 0)]
    return row[0].strip(), clean_num(row[1])


def make(slug):
    p = json.load(open(os.path.join(ROOT, f'data/posts/{slug}.json'), encoding='utf-8'))
    im = Image.new('RGB', (W, H), BLUE)
    d = ImageDraw.Draw(im)
    X = 72
    d.text((X, 78), cfg['name'], font=F(30, BOLD), fill=WHITE, anchor='lm')
    cat = CATN.get(p['category'], '')
    if cat:
        f = F(24, BOLD); tw = d.textlength(cat, font=f)
        d.rounded_rectangle([W - X - tw - 44, 54, W - X, 102], 24, fill=DEEP)
        d.text((W - X - 22, 78), cat, font=f, fill=WHITE, anchor='rm')
    # 제목: 2~3줄로 맞춘다
    size = 92
    while True:
        f = F(size); lines = wrap(d, p['title'], f, W - 2 * X)
        if (len(lines) <= 3 and all(d.textlength(l, font=f) <= W - 2 * X for l in lines)) or size <= 52:
            break
        size -= 4
    lh = int(size * 1.24)
    y = 168 + max(0, (3 - len(lines))) * lh // 3
    for l in lines:
        d.text((X, y), l, font=f, fill=WHITE, anchor='lt'); y += lh
    # 아래 흰 상자: 기준 + 금액
    label, num = pick(p)
    fn = F(54)
    while d.textlength(num, font=fn) > W - 2 * X - 72 and fn.size > 34:
        fn = F(fn.size - 2)
    fl = F(26, MED)
    while label and d.textlength(label, font=fl) > W - 2 * X - 72 and fl.size > 20:
        fl = F(fl.size - 1)
    bw = max(d.textlength(num, font=fn), d.textlength(label, font=fl) if label else 0) + 72
    bh = 150 if label else 110
    by = H - 64 - bh
    d.rounded_rectangle([X, by, X + bw, by + bh], 30, fill=WHITE)
    if label:
        d.text((X + 36, by + 42), label, font=fl, fill=SUB, anchor='lm')
        d.text((X + 36, by + 100), num, font=fn, fill=DEEP, anchor='lm')
    else:
        d.text((X + 36, by + bh // 2), num, font=fn, fill=DEEP, anchor='lm')
    out = os.path.join(ROOT, f'src/images/{slug}/01.jpg')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=88, optimize=True)
    return out


if __name__ == '__main__':
    args = sys.argv[1:]
    slugs = [os.path.basename(f)[:-5] for f in sorted(glob.glob(os.path.join(ROOT, 'data/posts/*.json')))] if args == ['--all'] else args
    for s in slugs:
        print(make(s))
