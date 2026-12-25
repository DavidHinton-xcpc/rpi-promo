#!/usr/bin/env python3
"""Final rebuild: convert ALL raw HTML files to markdown, deterministic, from scratch."""
import os, re, json, subprocess

BASE = 'https://blog.bigfisharc.cn'
OUT = '/home/xiachen/laofu-blog'
RAW = os.path.join(OUT, 'raw')
CONTENT_RE = re.compile(r'<article[^>]*>(.*?)</article>', re.S)
TITLE_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
DATE_RE = re.compile(r'<time[^>]*?datetime=["\']?([0-9]{4}-[0-9]{2}-[0-9]{2}T[^"\'\s>]+)')

# wipe previous outputs
for f in os.listdir(OUT):
    if f.endswith('.md'):
        os.remove(os.path.join(OUT, f))

records = []
for fname in sorted(os.listdir(RAW)):
    if not fname.endswith('.html'):
        continue
    slug = fname[:-5]
    url = f'{BASE}/blog/{slug}/'
    html = open(os.path.join(RAW, fname), encoding='utf-8', errors='replace').read()
    m = CONTENT_RE.search(html)
    if m:
        content = m.group(1)
    else:
        i, j = html.find('<article>'), html.find('<footer')
        if i < 0 or j <= i:
            records.append({'title': slug, 'url': url, 'error': 'no article bounds'})
            continue
        content = html[i + len('<article>'):j]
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
    records.append({'title': title, 'url': url, 'published': published,
                    'md_file': md_file, 'md_chars': len(md)})

json.dump(records, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
ok = [r for r in records if r.get('md_chars')]
bad = [r for r in records if not r.get('md_chars')]
files = [f for f in os.listdir(OUT) if f.endswith('.md')]
print(f'html in raw: {len(records)}  md written: {len(files)}  ok: {len(ok)}  failed: {len(bad)}')
for b in bad:
    print('  FAIL:', b['url'], b.get('error'))
assert len(files) == len(ok), 'file/record mismatch!'
undated = [f for f in files if f.startswith('undated')]
print('undated:', len(undated), undated)
years = sorted({r['published'][:4] for r in ok})
print('years:', years)
total = sum(r['md_chars'] for r in ok)
print(f'total content: {total} chars across {len(ok)} posts')
