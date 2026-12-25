#!/usr/bin/env python3
"""Fetch all articles from bigfish's Zola blog and store as markdown."""
import os, re, json, time, subprocess, urllib.request, xml.etree.ElementTree as ET

NS = {'a': 'http://www.w3.org/2005/Atom'}
BASE = 'https://blog.bigfisharc.cn'
OUT = '/home/xiachen/laofu-blog'
RAW = os.path.join(OUT, 'raw')
os.makedirs(RAW, exist_ok=True)
proxy = urllib.request.ProxyHandler({'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'})
opener = urllib.request.build_opener(proxy)
opener.addheaders = [('User-Agent', 'Mozilla/5.0 (X11; Linux x86_64) Firefox/128.0')]

feed = open(os.path.join(OUT, 'atom.xml'), 'rb').read()
root = ET.fromstring(feed)
entries = []
for e in root.findall('a:entry', NS):
    title = e.find('a:title', NS).text.strip()
    link = e.find('a:link', NS).get('href')
    pub = e.find('a:published', NS).text
    entries.append({'title': title, 'url': link, 'published': pub})
print(f'{len(entries)} entries in feed')

# Zola article page: main content inside <article> or div.article-content
CONTENT_RE = re.compile(r'<article[^>]*>(.*?)</article>', re.S)

results = []
for i, en in enumerate(entries, 1):
    url = en['url']
    slug = url.rstrip('/').split('/')[-1]
    raw_path = os.path.join(RAW, slug + '.html')
    if os.path.exists(raw_path) and os.path.getsize(raw_path) > 5000:
        html = open(raw_path, encoding='utf-8', errors='replace').read()
    else:
        for attempt in range(3):
            try:
                html = opener.open(url, timeout=30).read().decode('utf-8', 'replace')
                open(raw_path, 'w', encoding='utf-8').write(html)
                break
            except Exception as ex:
                print(f'  retry {attempt+1} {url}: {ex}')
                time.sleep(3)
        else:
            results.append({**en, 'error': 'fetch failed'})
            continue
        time.sleep(1.5)
    m = CONTENT_RE.search(html)
    if not m:
        results.append({**en, 'error': 'no <article>', 'bytes': len(html)})
        continue
    content_html = m.group(1)
    # strip script/style
    content_html = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', content_html, flags=re.S)
    # absolute-ize links & images
    content_html = content_html.replace('href="/', f'href="{BASE}/').replace('src="/', f'src="{BASE}/')
    # html -> markdown via pandoc
    p = subprocess.run(['pandoc', '-f', 'html', '-t', 'gfm-raw_html', '--wrap=none'],
                       input=content_html, capture_output=True, text=True)
    md = p.stdout.strip()
    date = en['published'][:10]
    md_file = os.path.join(OUT, f'{date}_{slug}.md')
    header = (f'---\ntitle: "{en["title"]}"\nurl: {url}\npublished: {en["published"]}\n'
              f'author: bigfish\nsource: blog.bigfisharc.cn\n---\n\n')
    open(md_file, 'w', encoding='utf-8').write(header + md + '\n')
    results.append({**en, 'md_file': md_file, 'md_chars': len(md)})
    print(f'[{i}/{len(entries)}] {date} {en["title"][:40]} -> {len(md)} chars')

json.dump(results, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
ok = [r for r in results if r.get('md_chars')]
bad = [r for r in results if not r.get('md_chars')]
print(f'\nOK: {len(ok)}  FAILED: {len(bad)}')
for b in bad:
    print('  FAIL:', b.get('published', '?')[:10], b['title'][:50], b.get('error'))
