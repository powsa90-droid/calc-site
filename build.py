#!/usr/bin/env python3
"""하우머치노트 정적 사이트 빌드 (계산기 + 비용 글).

data/config.json            사이트 설정
data/calcs/{slug}.json      계산기 메타·설명글·FAQ
src/calcs/{slug}.html       계산기 입력·결과 마크업
src/calcs/{slug}.js         계산 로직
src/assets/*                공통 CSS·JS (site/assets로 복사)
data/posts/{slug}.json      비용 글
src/images/{slug}/          글 이미지 (site/images로 복사)
출력: site/
"""
import json, glob, os, shutil, html, re, hashlib
from urllib.parse import quote
from datetime import date, datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, 'site')
cfg = json.load(open(os.path.join(ROOT, 'data/config.json'), encoding='utf-8'))
D = cfg['domain'].rstrip('/')
CATS = {c['id']: c for c in cfg['categories']}
BCATS = {c['id']: c for c in cfg.get('blog_categories', [])}
_clf = os.path.join(ROOT, 'data/clusters.json')
CLUSTERS = json.load(open(_clf, encoding='utf-8')) if os.path.exists(_clf) else []
CL = {c['id']: c for c in CLUSTERS}


def man(x):
    """만 원 단위 숫자를 '91만 5천'처럼 적는다."""
    m = int(x); r = round((x - m) * 10)
    return (f'{m:,}만' if m else '') + ((' ' if m else '') + f'{r}천' if r else '')


def ymd(d):
    return d.replace('-', '.')


def kdate(d):
    y, m, dd = d.split('-')
    return f'{int(m)}월 {int(dd)}일'
esc = html.escape
_sjs = os.path.join(ROOT, 'src/assets/search.js')
SEARCH_V = hashlib.md5(open(_sjs, 'rb').read()).hexdigest()[:8] if os.path.exists(_sjs) else '1'
ICON_SEARCH = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
SEARCH_PH = '예: 이사 비용, 퇴직금, 결혼식 비용'


def search_form(cls='', ph=SEARCH_PH, input_id=''):
    iid = f' id="{input_id}"' if input_id else ''
    return (f'<form class="sform ac {cls}" action="/search/" method="get" role="search">'
            f'<input{iid} name="q" type="search" placeholder="{esc(ph)}" aria-label="검색어">'
            f'<button type="submit" aria-label="검색">{ICON_SEARCH}</button></form>')


def load_calcs():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/calcs/*.json'))):
        c = json.load(open(f, encoding='utf-8'))
        c['form'] = open(os.path.join(ROOT, f'src/calcs/{c["slug"]}.html'), encoding='utf-8').read()
        c['js'] = os.path.exists(os.path.join(ROOT, f'src/calcs/{c["slug"]}.js'))
        out.append(c)
    out.sort(key=lambda c: c.get('order', 99))
    return out


def ad(n):
    return f'<div class="ad-slot" data-slot="{n}">{cfg["AD"]}</div>'


def nav(active=''):
    items = ''.join(f'<a href="/{c["id"]}/"{" class=on" if c["id"] == active else ""}>{esc(c["name"])}</a>' for c in CLUSTERS)
    more_on = active == 'more' or (active in BCATS and active not in CL)
    items += f'<a href="/more/"{" class=on" if more_on else ""}>그 밖의 비용</a>'
    items += f'<a href="/calculators/"{" class=on" if active in CATS or active == "calculators" else ""}>계산기</a>'
    return f'''<header class="top"><div class="wrap top-in">
<a class="logo" href="/">{esc(cfg["name"])}</a>
<nav class="cats">{items}</nav>
<a class="search-btn" id="searchBtn" href="/search/" aria-label="검색 (단축키 /)">{ICON_SEARCH}</a></div></header>
<div class="sx" id="sx" hidden><div class="sx-back" data-close></div>
<div class="sx-panel" role="dialog" aria-label="사이트 검색"><div class="wrap">
<div class="sx-head">{search_form('big ac-inline', '어떤 비용이 궁금하세요? 예: 이사 비용, 퇴직금')}
<button class="sx-close" type="button" data-close aria-label="검색창 닫기">×</button></div>
</div></div></div>'''


def footer():
    return f'''<footer class="foot"><div class="wrap">
<p class="foot-links"><a href="/about/">소개</a><a href="/contact/">문의</a><a href="/privacy/">개인정보처리방침</a><a href="{cfg["sister"]["url"]}">{esc(cfg["sister"]["name"])}</a></p>
<p class="foot-note">이 사이트의 비용과 계산 결과는 공개된 법령·고시·공식 자료와 직접 조사한 가격으로 만든 참고용 정보입니다. 실제 금액은 지역, 업체, 개인 상황에 따라 달라질 수 있습니다.</p>
<p class="foot-note">© {date.today().year} {esc(cfg["name"])}</p></div></footer>'''


def page(title, desc, path, body, extra_head='', active='', og_type='website', og_img=None):
    url = D + path
    og_img = og_img or f'{D}/assets/og.png'
    return f'''<!doctype html>
<html lang="ko"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{esc(cfg["name"])}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{og_img}">
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="/assets/style.css">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png"><meta name="theme-color" content="#2B5BFF">
<link rel="alternate" type="application/rss+xml" title="{esc(cfg["name"])}" href="{D}/rss.xml">
{extra_head}{cfg["HEAD_EXTRA"]}
</head><body>
{nav(active)}
{body}
{footer()}
<script>try{{var hit=JSON.stringify({{p:location.pathname,r:document.referrer,t:(location.search.match(/[?&]from=([^&#]*)/)||[])[1]||''}});if(!(navigator.sendBeacon&&navigator.sendBeacon('/api/hit',hit)))fetch('/api/hit',{{method:'POST',body:hit,keepalive:true}});}}catch(e){{}}</script>
<script src="/assets/search.js?v={SEARCH_V}" defer></script>
</body></html>'''


def render_guide(items):
    out = []
    for it in items:
        k, v = it[0], it[1]
        if k == 'H2':
            out.append(f'<h2>{esc(v)}</h2>')
        elif k == 'H3':
            out.append(f'<h3>{esc(v)}</h3>')
        elif k == 'P':
            out.append(f'<p>{v}</p>')
        elif k == 'NOTE':
            out.append(f'<p class="note">{v}</p>')
        elif k == 'TABLE':
            head, *rows = v
            th = ''.join(f'<th>{esc(h)}</th>' for h in head)
            trs = ''.join('<tr>' + ''.join(f'<td>{esc(str(x))}</td>' for x in r) + '</tr>' for r in rows)
            out.append(f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
        elif k == 'AD':
            out.append(ad(v))
    return '\n'.join(out)


def text_len(items):
    t = ' '.join(re.sub('<[^>]+>', '', str(i[1])) for i in items if i[0] in ('P', 'NOTE', 'H2', 'H3', 'TABLE'))
    return len(re.sub(r'\s', '', t))


def card(c):
    return (f'<a class="cl" href="/{c["slug"]}/"><strong>{esc(c["name"])}</strong>'
            f'<span>{esc(c["short"])}</span></a>')


def build_calc(c, calcs):
    path = f'/{c["slug"]}/'
    cat = CATS[c['category']]
    same = [x for x in calcs if x['category'] == c['category'] and x['slug'] != c['slug']]
    other = [x for x in calcs if x['category'] != c['category']]
    related = (same + other)[:4]
    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{a}</p></details>' for q, a in c.get('faq', []))
    ld = [{
        "@context": "https://schema.org", "@type": "WebApplication", "name": c['title'],
        "url": D + path, "applicationCategory": "FinanceApplication", "operatingSystem": "All",
        "description": c['desc'], "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
        "dateModified": c.get('updated', cfg['updated'])
    }, {
        "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": cfg['name'], "item": D + '/'},
            {"@type": "ListItem", "position": 2, "name": cat['name'], "item": f'{D}/{cat["id"]}/'},
            {"@type": "ListItem", "position": 3, "name": c['name'], "item": D + path}]
    }]
    if c.get('faq'):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub('<[^>]+>', '', a)}}
            for q, a in c['faq']]})
    head = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    basis = ''.join(f'<li>{b}</li>' for b in c.get('basis', []))
    if c.get('laws'):
        basis += '<li>근거 법령: ' + ' · '.join(f'<a href="https://www.law.go.kr/법령/{esc(u)}" rel="nofollow noopener" target="_blank">{esc(n)}</a>' for n, u in c['laws']) + '</li>'
    js = f'<script src="/assets/common.js"></script><script src="/assets/calc/{c["slug"]}.js"></script>' if c['js'] else ''
    body = f'''<main class="wrap">
<p class="crumb"><a href="/">홈</a> › <a href="/calculators/">계산기</a> › <a href="/{cat["id"]}/">{esc(cat["name"])}</a></p>
<h1>{esc(c["title"])}</h1>
<p class="lead">{c["lead"]}</p>
<section class="calc" id="calc">{c["form"]}</section>
<div class="basis"><strong>계산 기준</strong> <span class="upd">{c.get("updated", cfg["updated"])} 확인</span><ul>{basis}</ul></div>
{ad(1)}
<article class="guide">
{render_guide(c["guide"])}
</article>
{ad(3)}
<section class="faq"><h2>자주 묻는 질문</h2>{faq_html}</section>
{('<section class="related"><h2>관련 비용 정리</h2><div class="pgrid">' + "".join(post_card(p) for p in c.get("posts", [])) + '</div></section>') if c.get("posts") else ""}
<section class="related"><h2>함께 쓰면 좋은 계산기</h2><div class="grid">{"".join(card(x) for x in related)}</div></section>
</main>{js}'''
    os.makedirs(os.path.join(SITE, c['slug']), exist_ok=True)
    open(os.path.join(SITE, c['slug'], 'index.html'), 'w', encoding='utf-8').write(
        page(c['title'] + ' | ' + cfg['name'], c['desc'], path, body, ('<meta name="robots" content="noindex,follow">\n' if c.get('hidden') else '') + head, c['category'], 'article'))
    n = text_len(c['guide']) + text_len([['P', c['lead']]] + [['P', b] for b in c.get('basis', [])]) + sum(len(re.sub(r'\s', '', q + re.sub('<[^>]+>', '', a))) for q, a in c.get('faq', []))
    print(f'{c["slug"]:28s} guide_chars {n:5d} {"OK" if n >= 1500 else "FAIL(<1500)"}')



# ---------------- 비용 글 ----------------

def load_posts():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/posts/*.json'))):
        p = json.load(open(f, encoding='utf-8'))
        # 예약 글: "publish_at": "2026-12-04T13:00:00+09:00" 이 지나기 전에는 빌드에서 뺀다.
        # PREVIEW=1 python3 build.py 로 빌드하면 예약 글도 넣어 검사·미리보기할 수 있다.
        # .github/workflows/scheduled-publish.yml 이 시각이 지나면 커밋을 남겨 Cloudflare가 다시 빌드하게 한다.
        if p.get('publish_at') and datetime.fromisoformat(p['publish_at']) > datetime.now(KST) and not os.environ.get('PREVIEW'):
            print(f'예약: {p["slug"]} ({p["publish_at"]} 공개, 이번 빌드에서 제외)')
            continue
        p['img_url'] = f'/images/{p["slug"]}/01.jpg' if os.path.exists(os.path.join(ROOT, f'src/images/{p["slug"]}/01.jpg')) else ''
        out.append(p)
    out.sort(key=lambda p: (p['date'], p['slug']), reverse=True)
    return out


def post_card(p):
    n = len(p.get('sources', []))
    meta = f'{ymd(p.get("updated", p["date"]))} 확인' + (f', 출처 {n}곳' if n else '')
    return (f'<a class="pl" href="/{p["slug"]}/"><strong>{esc(p["title"])}</strong>'
            f'<span>{esc(p["desc"][:78])}…</span><i>{meta}</i></a>')


def render_post_body(items, calcs_by_slug):
    out = []
    for it in items:
        k, v = it[0], it[1]
        if k in ('H2', 'H3', 'P', 'NOTE', 'TABLE', 'AD'):
            out.append(render_guide([it]))
        elif k == 'EXP':
            out.append(f'<div class="exp"><span class="exp-tag">직접 겪어 보니</span><p>{v}</p></div>')
        elif k == 'EM':
            out.append(f'<p class="em">{v}</p>')
        elif k == 'CALC':
            c = calcs_by_slug.get(v)
            if c:
                out.append(f'<a class="calc-link" href="/{c["slug"]}/">'
                           f'<span><strong>{esc(c["name"])}로 직접 계산해 보기</strong><span class="card-desc">{esc(c["short"])}</span></span>'
                           f'<span class="cl-go">계산하기</span></a>')
        elif k == 'IMG':
            src, cap = v
            out.append(f'<figure class="pimg"><img src="{src}" alt="{esc(cap)}" loading="lazy"><figcaption>{esc(cap)}</figcaption></figure>')
    return '\n'.join(out)


def post_checks(p):
    body = p['body']
    first_h2 = next((i for i, x in enumerate(body) if x[0] == 'H2'), len(body))
    intro = ' '.join(re.sub('<[^>]+>', '', x[1]) for x in body[:first_h2] if x[0] in ('P', 'EM', 'EXP'))
    total = ' '.join(re.sub('<[^>]+>', '', str(x[1])) for x in body if x[0] in ('P', 'EM', 'EXP', 'NOTE', 'H2', 'H3', 'TABLE'))
    n_total = len(re.sub(r'\s', '', total))
    n_intro = len(re.sub(r'\s', '', intro))
    tables = sum(1 for x in body if x[0] == 'TABLE')
    srcs = len(p.get('sources', []))
    faqs = len(p.get('faq', []))
    raw = ' '.join(str(x[1]) for x in body)
    links = len(re.findall(r'href="/[a-z0-9-]+/"', raw)) + sum(1 for x in body if x[0] == 'CALC')
    n_title = len(p['title'])
    kw_core = [w for w in p['kw'].split() if w not in ('비용', '계산', '가격', '요금')] or p['kw'].split()
    title_amount = re.search(r'\d[\d,.]*\s*(만|천|억)?\s*원|\d+(\.\d+)?\s*%', p['title'])   # 제목에 답(금액·비율)을 적지 않는다
    title_ok = 13 <= n_title <= 24 and all(w in p['title'] for w in kw_core) and not title_amount
    desc_ok = bool(re.search(r'\d', p.get('desc', '')))               # 메타 설명에 핵심 금액(숫자)
    h2s = [x[1] for x in body if x[0] == 'H2']
    qh2 = sum(1 for h in h2s if h.strip().endswith('?'))               # 질문형 소제목 수
    new_rule = p['date'] >= '2026-12-10'                               # 2026-12-10부터 새 글은 2,000~4,000자
    min_total = 2000 if new_rule else 1500
    ok = (n_total >= min_total and (not new_rule or n_total <= 4000) and n_intro >= 300 and tables >= 1 and srcs >= 1 and faqs >= 5 and links >= 1
          and title_ok and desc_ok)
    rep = {w: raw.count(w) for w in REPEAT_WORDS if raw.count(w) > 2}
    warns = []
    if not title_ok:
        warns.append(f'제목 {n_title}자(13~24자, 키워드 핵심 단어 포함, 금액·비율 금지)')
    if not desc_ok:
        warns.append('메타 설명에 금액 없음')
    if qh2 < 3:
        warns.append(f'질문형 H2 {qh2}개(3개 이상 권장)')
    if rep:
        warns.append(f'반복 표현 {rep}')
    warn = f'  ({", ".join(warns)})' if warns else ''
    print(f'POST {p["slug"]:34s} total {n_total:5d} intro {n_intro:4d} title {n_title} qh2 {qh2} tables {tables} sources {srcs} faq {faqs} inlinks {links} {"OK" if ok else "FAIL"}{warn}')


def overlap_checks(posts):
    """같은 검색어를 두고 우리 글끼리 경쟁하지 않게: 키워드가 같으면 FAIL, 포함 관계면 경고."""
    norm = lambda s: re.sub(r'[\s·,]', '', s)
    seen = {}
    for p in posts:
        k = norm(p['kw'])
        for k2, s2 in seen.items():
            if k == k2:
                print(f'OVERLAP FAIL {p["slug"]} = {s2} (키워드 같음: {p["kw"]})')
            elif k in k2 or k2 in k:
                print(f'OVERLAP 확인 {p["slug"]} ~ {s2} (키워드 포함 관계, 각도가 다른지 확인)')
        seen[k] = p['slug']


REPEAT_WORDS = ['정리했습니다', '편이 정확합니다', '편이 낫습니다', '것이 좋습니다', '중요합니다', '확인하는 것이']


def build_post(p, posts, calcs_by_slug):
    path = f'/{p["slug"]}/'
    cat = BCATS[p['category']]
    # 최신 글 3개만 걸면 오래된 글은 내부 링크를 못 받아 색인이 늦어진다. 같은 카테고리에서 바로 다음(더 오래된) 글 3개를 돌아가며 건다.
    peers = [x for x in posts if x['category'] == p['category']]
    at = next((i for i, x in enumerate(peers) if x['slug'] == p['slug']), 0)
    same = (peers[at + 1:] + peers[:at])[:3]
    summ = ''
    if p.get('summary'):
        summ = ('<div class="summary"><strong>한눈에 보기</strong><table>'
                + ''.join(f'<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>' for a, b in p['summary']) + '</table></div>')
    srcs = ''
    if p.get('sources'):
        srcs = ('<section class="sources"><h2>참고한 자료</h2><ul>'
                + ''.join(f'<li><a href="{esc(u)}" rel="nofollow noopener" target="_blank">{esc(n)}</a></li>' for n, u in p['sources'])
                + f'</ul><p class="upd-note">가격과 기준은 {p.get("updated", p["date"])}에 확인했습니다. 시점과 지역, 업체에 따라 달라질 수 있습니다.</p></section>')
    faq_html = ''
    if p.get('faq'):
        faq_html = ('<section class="faq"><h2>자주 묻는 질문</h2>'
                    + ''.join(f'<details><summary>{esc(q)}</summary><p>{a}</p></details>' for q, a in p['faq']) + '</section>')
    rel_calcs = [calcs_by_slug[s] for s in p.get('calcs', []) if s in calcs_by_slug]
    rel_html = ''
    if same:
        rel_html += f'<section class="related"><h2>함께 보면 좋은 글</h2><div class="pgrid">{"".join(post_card(x) for x in same)}</div></section>'
    if rel_calcs:
        rel_html += f'<section class="related"><h2>관련 계산기</h2><div class="grid">{"".join(card(c) for c in rel_calcs)}</div></section>'
    if p['category'] in CL:
        k = CL[p['category']]
        rel_html = (f'<a class="calc-link alt" href="/{k["id"]}/"><span><strong>{esc(k["name"])} 가격표에서 다른 비용 보기</strong>'
                    f'<span class="card-desc">{esc(k["lead"])}</span></span><span class="cl-go">가격표 보기</span></a>') + rel_html
    hero = f'<img class="post-hero" src="{p["img_url"]}" alt="{esc(p.get("alt") or p["kw"])}">' if p['img_url'] else ''
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": p['title'], "description": p['desc'],
           "datePublished": p['date'], "dateModified": p.get('updated', p['date']),
           "image": D + p['img_url'] if p['img_url'] else f'{D}/assets/og.png',
           "author": {"@type": "Person", "name": OP['name'], "url": D + '/about/'},
           "publisher": {"@type": "Organization", "name": cfg['name']}, "mainEntityOfPage": D + path},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": cfg['name'], "item": D + '/'},
              {"@type": "ListItem", "position": 2, "name": cat['name'], "item": f'{D}/{cat["id"]}/'},
              {"@type": "ListItem", "position": 3, "name": p['title'], "item": D + path}]}]
    if p.get('faq'):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub('<[^>]+>', '', a)}} for q, a in p['faq']]})
    head = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    upd = f' · 업데이트 {p["updated"]}' if p.get('updated') and p['updated'] != p['date'] else ''
    body = (f'<main class="wrap post">\n<p class="crumb"><a href="/">홈</a> › <a href="/{cat["id"]}/">{esc(cat["name"])}</a></p>\n'
            f'<h1>{esc(p["title"])}</h1>\n<p class="post-meta">{p["date"]} 작성{upd} · 글 <a href="/about/">{esc(OP["name"])}</a></p>\n{hero}\n{summ}\n'
            f'<article class="guide">\n{render_post_body(p["body"], calcs_by_slug)}\n</article>\n{srcs}\n{ad(3)}\n{faq_html}\n{rel_html}\n</main>')
    os.makedirs(os.path.join(SITE, p['slug']), exist_ok=True)
    og = D + p['img_url'] if p['img_url'] else None
    open(os.path.join(SITE, p['slug'], 'index.html'), 'w', encoding='utf-8').write(
        page(p['title'], p['desc'], path, body, head, p['category'], 'article', og))
    post_checks(p)


def build_blog_cats(posts):
    for cat in cfg.get('blog_categories', []):
        if cat['id'] in CL:
            continue
        items = [p for p in posts if p['category'] == cat['id']]
        body = (f'<main class="wrap"><p class="crumb"><a href="/">홈</a> › <a href="/more/">그 밖의 비용</a></p><h1>{esc(cat["name"])} 비용</h1>'
                f'<p class="lead">{esc(cat["desc"])}</p><div class="pgrid">{"".join(post_card(p) for p in items) or "<p>곧 글이 올라옵니다.</p>"}</div></main>')
        os.makedirs(os.path.join(SITE, cat['id']), exist_ok=True)
        open(os.path.join(SITE, cat['id'], 'index.html'), 'w', encoding='utf-8').write(
            page(f'{cat["name"]} 비용 정리 | {cfg["name"]}', cat['desc'], f'/{cat["id"]}/', body, active=cat['id']))


def build_more(posts):
    secs = ''
    for cat in cfg.get('blog_categories', []):
        if cat['id'] in CL:
            continue
        items = [p for p in posts if p['category'] == cat['id']]
        if items:
            secs += (f'<section class="home-sec"><h2><a href="/{cat["id"]}/">{esc(cat["name"])}</a></h2>'
                     f'<div class="pgrid">{"".join(post_card(p) for p in items)}</div></section>')
    body = (f'<main class="wrap"><p class="crumb"><a href="/">홈</a></p><h1>그 밖의 비용</h1>'
            f'<p class="lead">가격표로 묶기 전인 분야의 비용 글입니다. 글마다 출처와 확인한 날짜를 적어 둡니다.</p>{secs}</main>')
    os.makedirs(os.path.join(SITE, 'more'), exist_ok=True)
    open(os.path.join(SITE, 'more', 'index.html'), 'w', encoding='utf-8').write(
        page(f'그 밖의 비용 정리 | {cfg["name"]}', '월급·세금, 자동차, 결혼·가족, 교육처럼 여러 분야의 비용 글 모음입니다.', '/more/', body, active='more'))


def price_text(r):
    ap = '약 ' if r.get('approx') else ''
    if r.get('rep') is not None:
        return f'{ap}{man(r["rep"])} 원'
    return f'{man(r["low"])}~{man(r["high"])} 원'


def price_table(cl, by_slug, full):
    rows = [r for r in cl['rows'] if r['slug'] in by_slug and (full or r.get('home'))]
    mx = cl.get('bar_max', 250)
    trs = ''
    for r in rows:
        p = by_slug[r['slug']]
        name = f'<th scope="row"><a href="/{p["slug"]}/">{esc(r["item"])}</a></th><td class="pt-b">{esc(r["basis"])}</td>'
        if not full:
            trs += f'<tr>{name}<td class="pt-n pt-rep">{price_text(r)}</td></tr>'
            continue
        lo, hi, rp = r.get('low'), r.get('high'), r.get('rep')
        a, b = (lo, hi) if lo is not None and hi is not None else (rp, rp)
        bar = ''
        if b is not None and b <= mx:
            w = max((b - a) / mx * 100, 2.4)
            bar = f'<span class="pt-bar"><i style="left:{min(a / mx * 100, 97.6):.1f}%;width:{w:.1f}%"></i></span>'
        ap = '약 ' if r.get('approx') and rp is not None else ''
        trs += (f'<tr>{name}<td class="pt-n">{man(lo) if lo is not None else ""}</td>'
                f'<td class="pt-n pt-rep">{ap + man(rp) if rp is not None else ""}</td>'
                f'<td class="pt-n">{man(hi) if hi is not None else ""}</td><td class="pt-r">{bar}</td>'
                f'<td class="pt-n pt-m">{len(p.get("sources", []))}곳</td><td class="pt-n pt-m">{ymd(p.get("updated", p["date"]))}</td></tr>')
    if full:
        head = (f'<th scope="col">항목</th><th scope="col">기준</th><th scope="col" class="pt-n">최저</th><th scope="col" class="pt-n">대표 금액</th>'
                f'<th scope="col" class="pt-n">최고</th><th scope="col">범위 (0~{mx}만 원)</th><th scope="col" class="pt-n">출처</th><th scope="col" class="pt-n">확인일</th>')
    else:
        head = '<th scope="col">항목</th><th scope="col">기준</th><th scope="col" class="pt-n">금액</th>'
    return f'<div class="pt-wrap"><table class="pt{" pt-full" if full else ""}"><thead><tr>{head}</tr></thead><tbody>{trs}</tbody></table></div>'


def check_log(posts, n=3):
    ev = [(p['date'], 1, f'{esc(p["kw"])} 글을 새로 올렸습니다.') for p in posts]
    upd = {}
    for p in posts:
        if p.get('updated') and p['updated'] != p['date']:
            upd[p['updated']] = upd.get(p['updated'], 0) + 1
    ev += [(d, 0, f'글 {c}개의 금액과 출처를 다시 확인했습니다.') for d, c in upd.items()]
    ev.sort(reverse=True)
    return ''.join(f'<div class="log-row"><b>{kdate(d)}</b><span>{t}</span></div>' for d, _, t in ev[:n])


def trust_html(posts):
    return (f'<section class="trust"><div class="trust-a"><h2>숫자를 확인하는 방법</h2>'
            f'<p>업체 가격은 공식 요금표를 세 곳 이상 모아 평균을 냅니다. 세금과 수수료는 법령의 요율로 계산합니다. 요율이 바뀌는 1월과 7월에 계산기를 모두 다시 확인합니다.</p>'
            f'<p class="trust-op"><b>{esc(OP["name"])}</b>회사에서는 경영기획과 총무 일을 하고, 집에서는 쌍둥이를 키웁니다. <a href="/about/">운영자 소개</a></p></div>'
            f'<div class="trust-b"><h2>확인 기록</h2>{check_log(posts)}</div></section>')


def build_cluster(cl, posts, calcs_by):
    by_slug = {p['slug']: p for p in posts}
    items = [p for p in posts if p['category'] == cl['id']]
    cs = [calcs_by[s] for s in cl.get('calcs', []) if s in calcs_by]
    mc = calcs_by.get(cl.get('main_calc'))
    last = max([p.get('updated', p['date']) for p in items] or [cfg['updated']])
    btn = f'<a class="pill pill-w" href="/{mc["slug"]}/">{esc(mc["name"])}로 계산하기</a>' if mc else ''
    body = (f'<main class="wrap wide"><div class="chero"><div><p class="crumb"><a href="/">홈</a></p><h1>{esc(cl["title"])}</h1>'
            f'<p>{esc(cl["intro"])} 마지막 확인은 {ymd(last)}입니다.</p></div>{btn}</div>'
            f'{price_table(cl, by_slug, True)}'
            f'<p class="pt-note">단위는 원입니다. 대표 금액은 확인한 곳들의 평균이나 중간값이고, 범위로만 확인한 항목은 대표 금액을, 한 가지 기준으로 확인한 항목은 최저와 최고를 비워 두었습니다.</p>'
            f'{ad(1)}'
            f'<div class="csplit"><section><h2>{esc(cl["name"])} 비용 글</h2><div class="pgrid one">{"".join(post_card(p) for p in items)}</div></section>'
            f'<aside><h2>{esc(cl["name"])} 계산기</h2><div class="grid one">{"".join(card(c) for c in cs)}</div>'
            f'<div class="tip"><h3>나는 얼마 냈는지 알려 주세요</h3><p>실제로 낸 금액을 지역, 시기와 함께 보내 주시면 확인한 뒤 가격표에 반영합니다.</p>'
            f'<a class="pill" href="/contact/">낸 금액 보내기</a></div></aside></div>'
            f'{trust_html(posts)}</main>')
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": cfg['name'], "item": D + '/'},
        {"@type": "ListItem", "position": 2, "name": cl['name'], "item": f'{D}/{cl["id"]}/'}]}
    os.makedirs(os.path.join(SITE, cl['id']), exist_ok=True)
    open(os.path.join(SITE, cl['id'], 'index.html'), 'w', encoding='utf-8').write(
        page(f'{cl["title"]} | {cfg["name"]}', cl['desc'], f'/{cl["id"]}/', body,
             f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>', active=cl['id']))


HOME_CALC = '''<div class="hc"><h2>전세 중개수수료 계산기</h2>
<label for="hcAmt">전세 보증금 (만 원)</label>
<input id="hcAmt" type="text" inputmode="numeric" autocomplete="off" value="30,000">
<div class="hc-pre"><button type="button" data-v="10000">1억</button><button type="button" data-v="20000">2억</button><button type="button" data-v="30000" class="on">3억</button><button type="button" data-v="50000">5억</button><button type="button" data-v="70000">7억</button></div>
<div class="hc-res"><span>내가 내는 중개수수료 상한 (부가세 포함)</span><b id="hcOut">990,000원</b></div>
<p class="hc-note">적용 요율 <span id="hcRate">0.3%</span>. 공인중개사법 시행규칙 제20조의 주택 임대차 요율입니다. <a href="/brokerage-fee/">매매와 월세 계산하기</a></p></div>
<script>(function(){var L=[[5e7,.005,2e5],[1e8,.004,3e5],[6e8,.003,0],[12e8,.004,0],[15e8,.005,0],[Infinity,.006,0]],i=document.getElementById('hcAmt'),o=document.getElementById('hcOut'),r=document.getElementById('hcRate'),b=document.querySelectorAll('.hc-pre button');
function run(){var m=Number(i.value.replace(/[^0-9]/g,''))||0,a=m*1e4,rt=0,cap=0;for(var k=0;k<L.length;k++){if(a<L[k][0]){rt=L[k][1];cap=L[k][2];break}}var f=Math.floor(a*rt);if(cap&&f>cap)f=cap;var t=f+Math.floor(f*.1);o.textContent=t.toLocaleString('ko-KR')+'원';r.textContent=(rt*100).toFixed(1)+'%'+(cap?' (한도 '+cap.toLocaleString('ko-KR')+'원)':'');i.value=m?m.toLocaleString('ko-KR'):'';b.forEach(function(x){x.classList.toggle('on',Number(x.dataset.v)===m)})}
i.addEventListener('input',run);b.forEach(function(x){x.addEventListener('click',function(){i.value=x.dataset.v;run()})});run()})();</script>'''


def build_home(calcs, posts):
    by_slug = {p['slug']: p for p in posts}
    calcs_by = {c['slug']: c for c in calcs}
    secs = ''
    for cl in CLUSTERS:
        cs = [calcs_by[s] for s in cl.get('calcs', []) if s in calcs_by]
        secs += (f'<section class="csec"><div class="csec-l"><h2>{esc(cl["name"])}</h2><p>{esc(cl["lead"])}</p>'
                 f'{price_table(cl, by_slug, False)}<a class="pill" href="/{cl["id"]}/">{esc(cl["name"])} 가격표 전체 보기</a></div>'
                 f'<div class="csec-r"><h3>{esc(cl["name"])} 계산기</h3><div class="grid one">{"".join(card(c) for c in cs)}</div></div></section>')
    rest = [p for p in posts if p['category'] not in CL][:6]
    rest_sec = (f'<section class="home-sec"><h2><a href="/more/">그 밖의 비용</a></h2><div class="pgrid">{"".join(post_card(p) for p in rest)}</div>'
                f'<a class="pill pill-g" href="/more/">그 밖의 비용 글 모두 보기</a></section>') if rest else ''
    first = CLUSTERS[0] if CLUSTERS else None
    btns = (f'<a class="pill pill-w" href="/{first["id"]}/">{esc(first["name"])} 가격표</a>' if first else '') + '<a class="pill pill-o" href="/calculators/">계산기 전체</a>'
    body = (f'<div class="wrap wide"><div class="hpanel"><div class="hp-l"><h1>생활 속 돈 나가는 일, 얼마인지 먼저 계산해 보세요</h1>'
            f'<p>이사, 집수리, 육아처럼 살면서 돈이 나가는 일을 법정 요율과 업체 공개 가격으로 계산합니다. 금액마다 계산식과 확인한 날짜를 적습니다.</p>'
            f'<div class="hp-btns">{btns}</div></div><div class="hp-r">{HOME_CALC}</div></div></div>'
            f'<main class="wrap wide">{secs}{ad(1)}{rest_sec}{trust_html(posts)}</main>')
    ld = {"@context": "https://schema.org", "@type": "WebSite", "name": cfg['name'], "url": D + '/'}
    open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(
        page(f'{cfg["name"]} - 생활 비용 계산기와 가격표', '이사비, 중개수수료, 입주청소비처럼 생활 속에서 돈이 나가는 일을 법정 요율과 업체 공개 가격으로 직접 계산합니다. 금액마다 출처와 확인한 날짜를 적습니다.', '/', body,
             f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'))


def build_calc_index(calcs):
    secs = ''
    for cat in cfg['categories']:
        items = [c for c in calcs if c['category'] == cat['id']]
        if items:
            secs += f'<section class="home-sec"><h2><a href="/{cat["id"]}/">{esc(cat["name"])}</a></h2><div class="grid">{"".join(card(c) for c in items)}</div></section>'
    body = (f'<main class="wrap"><p class="crumb"><a href="/">홈</a></p><h1>생활 계산기</h1>'
            f'<p class="lead">계산기마다 적용한 법령·고시와 기준일을 함께 적어 둡니다. 마지막 확인 {cfg["updated"]}</p>{secs}</main>')
    os.makedirs(os.path.join(SITE, 'calculators'), exist_ok=True)
    open(os.path.join(SITE, 'calculators', 'index.html'), 'w', encoding='utf-8').write(
        page(f'생활 계산기 모음 | {cfg["name"]}', '연봉 실수령액, 퇴직금, 실업급여, 대출 이자, 취득세, 중개수수료 등 생활 계산기 모음.', '/calculators/', body, active='calculators'))


def build_cats(calcs):
    for cat in cfg['categories']:
        items = [c for c in calcs if c['category'] == cat['id']]
        body = (f'<main class="wrap"><p class="crumb"><a href="/">홈</a> › <a href="/calculators/">계산기</a></p><h1>{esc(cat["name"])} 계산기</h1>'
                f'<p class="lead">{esc(cat["desc"])}</p><div class="grid">{"".join(card(c) for c in items) or "<p>준비 중입니다.</p>"}</div></main>')
        os.makedirs(os.path.join(SITE, cat['id']), exist_ok=True)
        open(os.path.join(SITE, cat['id'], 'index.html'), 'w', encoding='utf-8').write(
            page(f'{cat["name"]} 계산기 | {cfg["name"]}', cat['desc'], f'/{cat["id"]}/', body,
                 '' if items else '<meta name="robots" content="noindex,follow">\n', active=cat['id']))


def strip(t):
    return re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', html.unescape(str(t)))).strip()


def popular_words(posts, calcs):
    """많이 찾는 검색어 기본값: config.popular_searches → 최신 글 키워드 → 계산기 이름. 실제 검색 기록이 쌓이면 /api/popular-searches가 앞에 붙는다."""
    out = list(cfg.get('popular_searches') or [])
    for w in [p['kw'] for p in posts[:6]] + [c['name'].replace(' 계산기', '') for c in calcs[:4]]:
        if w not in out:
            out.append(w)
    return out[:10]


def search_index(posts, calcs):
    idx, words = [], {}

    def add(w, wt):
        w = re.sub(r'\s+', ' ', str(w)).strip(' ?·,!')
        if 2 <= len(w) <= 30:
            words[w] = max(words.get(w, 0), wt)
    for p in posts:
        heads = [strip(x[1]) for x in p['body'] if x[0] in ('H2', 'H3')]
        text = [strip(x[1]) for x in p['body'] if x[0] in ('P', 'EM', 'EXP', 'NOTE')]
        cat = BCATS.get(p['category'], {}).get('name', '')
        idx.append({'y': 'post', 't': p['title'], 'k': p['kw'], 'd': p['desc'], 'c': cat, 'u': f'/{p["slug"]}/',
                    'i': p['img_url'], 'dt': p['date'], 'h': heads, 'q': [f[0] for f in p.get('faq', [])],
                    'g': p.get('tags', []), 'x': ' '.join(text)[:3000]})
        add(p['kw'], 10)
        for t in p.get('tags', []):
            add(t, 8)
        for part in re.split(r'[,?·:]', p['title']):
            if not re.search(r'\d', part):
                add(part, 6)
        for h in heads:
            add(h, 4)
    for c in calcs:
        g = c.get('guide', [])
        heads = [strip(x[1]) for x in g if x[0] in ('H2', 'H3')]
        text = [strip(c.get('lead', ''))] + [strip(x[1]) for x in g if x[0] in ('P', 'NOTE')]
        idx.append({'y': 'calc', 't': c['name'], 'k': c['name'], 'd': c['short'] + '. ' + c['desc'], 'c': '계산기',
                    'u': f'/{c["slug"]}/', 'i': '', 'ic': c.get('icon', '≡'), 'dt': '', 'h': heads,
                    'q': [f[0] for f in c.get('faq', [])], 'g': [CATS[c['category']]['name']], 'x': ' '.join(text)[:3000]})
        add(c['name'], 9)
        add(c['name'].replace(' 계산기', ''), 9)
        for h in heads:
            add(h, 3)
    for c in cfg.get('blog_categories', []):
        add(c['name'] + ' 비용', 3)
    for c in cfg['categories']:
        add(c['name'] + ' 계산기', 3)
    alltext = ' '.join(' '.join([i['t'], i['k'], i['d'], i['x']] + i['h'] + i['q']) for i in idx).replace(' ', '')
    syn = [g for g in cfg.get('search_synonyms', []) if any(t.replace(' ', '') in alltext for t in g)]
    for g in syn:
        for t in g:
            if t.replace(' ', '') in alltext:
                add(t, 2)
    return {'posts': idx, 'words': sorted(([w, v] for w, v in words.items()), key=lambda x: -x[1]),
            'syn': syn, 'pop': popular_words([p for p in posts], calcs)}


def build_search(posts, calcs):
    body = (f'<main class="wrap"><section class="search-box"><h1>검색</h1>'
            f'<p class="lead">비용 글 {len(posts)}개와 계산기 {len(calcs)}개를 제목·본문·자주 묻는 질문까지 한 번에 찾아 드립니다.</p>'
            f'{search_form("big", SEARCH_PH, "q")}'
            f'<p class="search-info" id="info">검색 중입니다…</p><div class="sr-rel" id="rel"></div></section>'
            f'<div class="chips sr-tabs" id="tabs"></div><div class="sr-list" id="results"></div>'
            f'<noscript><p class="sr-none">검색은 자바스크립트가 켜져 있어야 동작합니다. <a href="/">최신 글 보기</a></p></noscript></main>')
    os.makedirs(os.path.join(SITE, 'search'), exist_ok=True)
    open(os.path.join(SITE, 'search', 'index.html'), 'w', encoding='utf-8').write(
        page(f'검색 | {cfg["name"]}', f'{cfg["name"]} 비용 글·계산기 검색', '/search/', body, '<meta name="robots" content="noindex,follow">\n'))
    open(os.path.join(SITE, 'search.json'), 'w', encoding='utf-8').write(json.dumps(search_index(posts, calcs), ensure_ascii=False))


OP = cfg.get('operator', {"name": cfg['name'], "role": cfg['name'] + " 운영자"})
ABOUT = (f'<p>{cfg["name"]}는 "이거 얼마 들어?"라는 질문에 숫자로 답하는 생활 비용 사이트입니다. 결혼과 이사, 장례 같은 큰 행사부터 가전 전기세나 자격증 응시료 같은 작은 지출까지, 실제로 얼마가 드는지를 공식 자료와 직접 계산한 숫자로 정리합니다. 연봉 실수령액, 퇴직금, 대출 이자, 취득세처럼 자주 필요한 계산은 무료 계산기로 바로 해 볼 수 있습니다.</p>'
         f'<h2>운영자 소개</h2>'
         f'<p>안녕하세요, {cfg["name"]}를 운영하는 {esc(OP["name"])}입니다. 회사에서는 경영기획과 총무 일을 하고, 집에서는 쌍둥이를 키우는 아빠입니다. 총무 일을 하다 보니 견적을 받아 비교하고 "이건 얼마가 적당한가"를 따지는 일이 몸에 배어 있습니다. 그런데 쌍둥이를 맞이하면서 분만, 산후조리원, 예방접종처럼 처음 겪는 비용이 한꺼번에 몰려오자, 정작 우리 집 일에는 숫자가 흩어져 있거나 기준이 적혀 있지 않아 답답한 경우가 많았습니다.</p>'
         f'<p>그래서 회사에서 하던 방식 그대로 공식 자료를 찾고, 조건을 바꿔 가며 직접 계산해 정리하기 시작한 것이 이 사이트입니다. 숫자 하나를 쓰더라도 어디서 확인했는지, 어떤 조건으로 계산했는지를 함께 적고, 제가 직접 겪어 본 비용은 글 안에 따로 표시해 둡니다.</p>'
         '<h2>글을 쓰는 원칙</h2>'
         '<p>첫째, 금액과 기준은 정부 기관, 공공기관, 업체의 공식 안내처럼 확인 가능한 자료에서만 가져옵니다. 다른 사람의 블로그에 적힌 숫자를 그대로 옮기지 않으며, 확인하지 못한 숫자는 쓰지 않습니다.</p>'
         '<p>둘째, 글마다 직접 계산한 표를 넣습니다. 인원별, 평형별, 근무일수별처럼 조건을 바꿔 가며 직접 계산해 보고, 표 위에 어떤 기준으로 계산했는지를 적어 둡니다. 계산기는 고용노동부, 국민연금공단, 국민건강보험공단, 국세청, 한국은행, 국가법령정보센터가 공개한 법령과 고시를 기준으로 만들었습니다.</p>'
         '<p>셋째, 글 아래에는 참고한 자료와 확인한 날짜를 적고, 요율이나 가격이 바뀌면 다시 확인해 고칩니다. 잘못된 숫자를 발견하시면 알려 주시는 대로 바로 확인하겠습니다.</p>'
         f'<h2>연락처</h2><p>오류 제보나 다뤄 줬으면 하는 비용 주제가 있으시면 <a href="mailto:{cfg["email"]}">{cfg["email"]}</a>으로 보내 주세요. <a href="/contact/">문의 페이지</a>에서도 안내하고 있습니다.</p>'
         f'<p>사이트의 비용과 계산 결과는 참고용 정보입니다. 지역, 업체, 개인 상황에 따라 실제 금액은 달라질 수 있으니 중요한 결정 전에는 해당 기관이나 업체에 확인하시기 바랍니다. 이사·행정 절차처럼 방법을 다룬 생활 정보는 자매 사이트 <a href="{cfg["sister"]["url"]}">{cfg["sister"]["name"]}</a>에서 볼 수 있습니다.</p>')
CONTACT = ('<p>잘못된 금액이나 계산 오류 제보, 다뤄 줬으면 하는 비용 주제, 제휴 문의는 아래 이메일로 보내 주세요. 오류 제보는 해당 글 주소와 고칠 내용을 함께 적어 주시면 더 빨리 확인할 수 있습니다.</p>'
           f'<p class="mail"><a href="mailto:{cfg["email"]}">{cfg["email"]}</a></p>'
           '<p>보내 주신 내용은 확인 후 순서대로 답변드립니다. 개인의 급여·세금 상담은 법적 효력이 있는 답변을 드리기 어려우므로 고용노동부(국번 없이 1350), 국세청(국번 없이 126) 같은 공식 상담 창구를 이용해 주세요.</p>')


STATIC = {
    'about': ('소개', '하우머치노트를 소개합니다.', ABOUT),
    'contact': ('문의', '하우머치노트 문의 안내', CONTACT),
    'privacy': ('개인정보처리방침', '하우머치노트 개인정보처리방침', f'''
<p>{cfg["name"]}(이하 "사이트")은 이용자의 개인정보를 소중히 여기며 관련 법령을 지킵니다.</p>
<h2>1. 수집하는 정보</h2><p>사이트는 회원가입을 받지 않으며 이름, 연락처 같은 개인정보를 직접 수집하지 않습니다. 계산기에 입력한 숫자는 이용자의 브라우저 안에서만 계산되며 서버로 전송되거나 저장되지 않습니다.</p>
<h2>2. 자동으로 수집되는 정보</h2><p>방문 통계와 서비스 개선을 위해 접속 기록, 브라우저 종류, 방문 페이지 같은 정보가 쿠키 또는 이와 비슷한 기술로 자동 수집될 수 있습니다. 이 정보로 개인을 식별하지 않습니다.</p>
<h2>3. 광고</h2><p>사이트는 Google 애드센스 등 제3자 광고 서비스를 사용할 수 있습니다. Google을 포함한 제3자 광고 사업자는 쿠키를 사용해 이용자의 이전 방문 기록을 바탕으로 광고를 보여 줄 수 있습니다. 이용자는 <a href="https://adssettings.google.com" rel="nofollow">Google 광고 설정</a>에서 맞춤 광고를 끌 수 있으며, 자세한 내용은 <a href="https://policies.google.com/technologies/ads" rel="nofollow">Google 광고 정책</a>에서 확인할 수 있습니다.</p>
<h2>4. 쿠키 거부</h2><p>이용자는 브라우저 설정에서 쿠키 저장을 거부하거나 삭제할 수 있습니다. 쿠키를 거부해도 글과 계산기 이용에는 지장이 없습니다.</p>
<h2>5. 문의</h2><p>개인정보 관련 문의는 <a href="mailto:{cfg["email"]}">{cfg["email"]}</a>로 보내 주세요.</p>
<p>시행일: {cfg["updated"]}</p>'''),
}



def build_static():
    for slug, (t, d, content) in STATIC.items():
        os.makedirs(os.path.join(SITE, slug), exist_ok=True)
        body = f'<main class="wrap"><h1>{t}</h1><article class="guide">{content}</article></main>'
        open(os.path.join(SITE, slug, 'index.html'), 'w', encoding='utf-8').write(page(f'{t} | {cfg["name"]}', d, f'/{slug}/', body))


def build_feeds(calcs, posts):
    # 목록 페이지의 lastmod는 그 안에서 가장 최근에 고친 글 날짜로 적는다
    def latest(items):
        return max([x.get('updated', x.get('date', cfg['updated'])) for x in items] + [cfg['updated']])
    more = [p for p in posts if p['category'] not in CL]
    urls = [('/', latest(posts))]
    urls += [(f'/{c["id"]}/', latest([p for p in posts if p['category'] == c['id']])) for c in cfg.get('blog_categories', [])]
    urls += [('/more/', latest(more))] if more else []
    urls += [(f'/{p["slug"]}/', p.get('updated', p['date'])) for p in posts]
    urls += [('/calculators/', cfg['updated'])] + [(f'/{c["id"]}/', cfg['updated']) for c in cfg['categories'] if any(x['category'] == c['id'] for x in calcs)]
    urls += [(f'/{c["slug"]}/', c.get('updated', cfg['updated'])) for c in calcs]
    urls += [(u, cfg['updated']) for u in ('/about/', '/contact/', '/privacy/')]
    sm = ''.join(f'<url><loc>{D}{u}</loc><lastmod>{d}</lastmod></url>' for u, d in urls)
    open(os.path.join(SITE, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')

    def rfc(d):
        y, m, dd = map(int, d.split('-'))
        return date(y, m, dd).strftime('%a, %d %b %Y 09:00:00 +0900')
    def rss_img(slug):
        # 핀터레스트 RSS 자동 핀용 대표 이미지 (없으면 빈 문자열)
        f = os.path.join(ROOT, f'src/images/{slug}/01.jpg')
        if not os.path.exists(f):
            return ''
        u = f'{D}/images/{slug}/01.jpg'
        return f'<enclosure url="{u}" length="{os.path.getsize(f)}" type="image/jpeg"/><media:content url="{u}" medium="image" type="image/jpeg"/>'
    feed = [(p['title'], p['slug'], p['desc'], rfc(p['date'])) for p in posts[:20]]
    if len(feed) < 20:
        feed += [(c['title'], c['slug'], c['desc'], 'Sun, 22 Nov 2026 12:00:00 +0900') for c in calcs[:20 - len(feed)]]
    items = ''.join(f'<item><title>{esc(t)}</title><link>{D}/{s_}/</link><guid>{D}/{s_}/</guid><description>{esc(d_)}</description><pubDate>{pd}</pubDate>{rss_img(s_)}</item>' for t, s_, d_, pd in feed)
    open(os.path.join(SITE, 'rss.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel><title>{esc(cfg["name"])}</title><link>{D}/</link><description>{esc(cfg["tagline"])}</description><language>ko</language>{items}</channel></rss>')
    open(os.path.join(SITE, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\nSitemap: {D}/sitemap.xml\n')
    if cfg.get('ADS_TXT'):
        open(os.path.join(SITE, 'ads.txt'), 'w').write(cfg['ADS_TXT'] + '\n')


def build_admin_titles(calcs, posts):
    # 관리자 통계 화면에서 주소를 제목으로 바꿔 보여 주기 위한 목록(/admin/ 아래라 비밀번호로 보호됨)
    rows = [{'u': f"/{p['slug']}/", 't': p['title'], 'dt': p['date']} for p in posts]
    rows += [{'u': f"/{c['slug']}/", 't': '계산기: ' + c['name']} for c in calcs]
    rows += [{'u': f"/{c['id']}/", 't': '카테고리: ' + c['name']} for c in cfg['categories'] + cfg.get('blog_categories', [])]
    rows += [{'u': u, 't': t} for u, t in [('/', '메인 화면'), ('/search/', '검색'), ('/calculators/', '계산기 모음'), ('/about/', '소개'), ('/contact/', '문의'), ('/privacy/', '개인정보처리방침')]]
    os.makedirs(os.path.join(SITE, 'admin'), exist_ok=True)
    json.dump(rows, open(os.path.join(SITE, 'admin', 'titles.json'), 'w'), ensure_ascii=False)


def copy_assets():
    dst = os.path.join(SITE, 'assets')
    shutil.copytree(os.path.join(ROOT, 'src/assets'), dst, dirs_exist_ok=True)
    shutil.copy(os.path.join(ROOT, 'src/assets/favicon.ico'), os.path.join(SITE, 'favicon.ico'))
    os.makedirs(os.path.join(dst, 'calc'), exist_ok=True)
    for f in glob.glob(os.path.join(ROOT, 'src/calcs/*.js')):
        shutil.copy(f, os.path.join(dst, 'calc', os.path.basename(f)))
    if os.path.isdir(os.path.join(ROOT, 'src/admin')):
        shutil.copytree(os.path.join(ROOT, 'src/admin'), os.path.join(SITE, 'admin'), dirs_exist_ok=True)
    if os.path.isdir(os.path.join(ROOT, 'src/images')):
        shutil.copytree(os.path.join(ROOT, 'src/images'), os.path.join(SITE, 'images'), dirs_exist_ok=True)


if __name__ == '__main__':
    os.makedirs(SITE, exist_ok=True)
    copy_assets()
    calcs = load_calcs()
    posts = load_posts()
    overlap_checks(posts)
    slugs = [c['slug'] for c in calcs] + [p['slug'] for p in posts] + [c['id'] for c in cfg['categories']] + [c['id'] for c in cfg.get('blog_categories', [])] + ['search', 'admin', 'api', 'assets', 'images', 'more']
    dup = {x for x in slugs if slugs.count(x) > 1}
    if dup:
        raise SystemExit(f'slug 중복: {dup}')
    by = {c['slug']: c for c in calcs}
    allcalcs = calcs
    # hidden: true 계산기는 페이지는 만들되 noindex, 메뉴·사이트맵·검색·추천 목록에서는 뺀다
    calcs = [c for c in allcalcs if not c.get('hidden')]
    for c in allcalcs:
        c['posts'] = [p for p in posts if c['slug'] in p.get('calcs', [])][:4]
        build_calc(c, calcs)
    for p in posts:
        build_post(p, posts, by)
    build_home(calcs, posts)
    build_calc_index(calcs)
    build_cats(calcs)
    build_blog_cats(posts)
    build_more(posts)
    for cl in CLUSTERS:
        build_cluster(cl, posts, by)
    build_static()
    build_search(posts, calcs)
    build_feeds(calcs, posts)
    build_admin_titles(calcs, posts)
    print(f'built {len(calcs)} calculators, {len(posts)} posts')
