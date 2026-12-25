#!/usr/bin/env python3
"""Round 3: fix undated files (unquoted datetime attrs) + jvm-class-file (unclosed <article>)."""
import os, re, json, subprocess

BASE = 'https://blog.bigfisharc.cn'
OUT = '/home/xiachen/laofu-blog'
RAW = os.path.join(OUT, 'raw')
CONTENT_RE = re.compile(r'<article[^>]*>(.*?)</article>', re.S)
TITLE_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
# Zola emits some attrs without quotes: <time datetime=2024-01-01T17:48:18+08:00>
DATE_RE = re.compile(r'<time[^>]*?datetime=["\']?([0-9]{4}-[0-9]{2}-[0-9]{2}T[^"\'\s>]+)')

def to_md(url, slug, html):
    m = CONTENT_RE.search(html)
    if not m:
        i = html.find('<article>')
        j = html.find('<footer', i)
        if i >= 0 and j > i:
            content = html[i + len('<article>'):j]
        else:
            return None, None, 'no article bounds'
    else:
        content = m.group(1)
    tm, dm = TITLE_RE.search(html), DATE_RE.search(html)
    title = re.sub(r'<[^>]+>', '', tm.group(1)).strip() if tm else slug
    published = dm.group(1) if dm else 'unknown'
    content = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', content, flags=re.S)
    content = content.replace('href="/', f'href="{BASE}/').replace('src="/', f'src="{BASE}/')
    p = subprocess.run(['pandoc', '-f', 'html', '-t', 'gfm-raw_html', '--wrap=none'],
                       input=content, capture_output=True, text=True)
    md = p.stdout.strip()
    date = published[:10] if published != 'unknown' else 'undated'
    md_file = os.path.join(OUT, f'{date}_{slug}.md')
    header = (f'---\ntitle: "{title}"\nurl: {url}\npublished: {published}\n'
              f'author: bigfish\nsource: blog.bigfisharc.cn\n---\n\n')
    open(md_file, 'w', encoding='utf-8').write(header + md + '\n')
    return {'title': title, 'url': url, 'published': published, 'md_file': md_file,
            'md_chars': len(md)}, md_file, None

index = json.load(open(os.path.join(OUT, 'index.json')))
by_url = {r['url'].rstrip('/'): r for r in index}
fixed = 0
for fname in sorted(os.listdir(RAW)):
    slug = fname[:-5]
    url = f'{BASE}/blog/{slug}/'
    r = by_url.get(url)
    need = (r is None) or (r.get('published') in (None, 'unknown')) or (not r.get('md_chars'))
    if not need:
        continue
    html = open(os.path.join(RAW, fname), encoding='utf-8', errors='replace').read()
    rec, md_file, err = to_md(url, slug, html)
    if rec:
        old = r.get('md_file') if r else None
        if old and old != md_file and os.path.exists(old):
            os.remove(old)
        by_url[url] = rec
        fixed += 1
        print(f"fixed {rec['published'][:10]} {rec['title'][:40]}")
    else:
        print(f'STILL FAIL {slug}: {err}')

json.dump(list(by_url.values()), open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
ok = [r for r in by_url.values() if r.get('md_chars')]
bad = [r for r in by_url.values() if not r.get('md_chars')]
print(f'\nfinal: {len(ok)} ok, {len(bad)} failed; fixed {fixed} this round')
years = sorted({r['published'][:4] for r in ok})
print('years:', years)
