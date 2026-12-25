#!/usr/bin/env python3
"""Round 2: fetch ALL blog posts from sitemap (feed only had latest 20)."""
import os, re, json, time, subprocess, urllib.request

BASE = 'https://blog.bigfisharc.cn'
OUT = '/home/xiachen/laofu-blog'
RAW = os.path.join(OUT, 'raw')
os.makedirs(RAW, exist_ok=True)
opener = urllib.request.build_opener()  # direct connection; set proxy handler if needed
opener.addheaders = [('User-Agent', 'Mozilla/5.0 (X11; Linux x86_64) Firefox/128.0')]

sitem = opener.open(BASE + '/sitemap.xml', timeout=30).read().decode('utf-8')
urls = sorted(set(re.findall(r'<loc>([^<]+/blog/[^<]+)</loc>', sitem)))
print(f'{len(urls)} post urls in sitemap')

# already done (from round-1 index)
done = {}
for r in json.load(open(os.path.join(OUT, 'index.json'))):
    if r.get('md_file'):
        done[r['url'].rstrip('/')] = r
todo = [u for u in urls if u.rstrip('/') not in done]
print(f'{len(done)} already fetched, {len(todo)} to fetch')

CONTENT_RE = re.compile(r'<article[^>]*>(.*?)</article>', re.S)
TITLE_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
DATE_RE = re.compile(r'<time[^>]*datetime="([^"]+)"', re.S)

results = list(done.values())
for i, url in enumerate(todo, 1):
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
                print(f'  retry {attempt+1}: {ex}')
                time.sleep(3)
        else:
            results.append({'title': slug, 'url': url, 'error': 'fetch failed'})
            continue
        time.sleep(1.2)
    m = CONTENT_RE.search(html)
    if not m:
        results.append({'title': slug, 'url': url, 'error': 'no <article>', 'bytes': len(html)})
        continue
    content = m.group(1)
    tm = TITLE_RE.search(html)
    dm = DATE_RE.search(html)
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
    results.append({'title': title, 'url': url, 'published': published, 'md_file': md_file, 'md_chars': len(md)})
    print(f'[{i}/{len(todo)}] {date} {title[:45]} -> {len(md)} chars')

json.dump(results, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
ok = [r for r in results if r.get('md_chars')]
bad = [r for r in results if not r.get('md_chars')]
print(f'\nTOTAL OK: {len(ok)}/{len(urls)}  FAILED: {len(bad)}')
for b in bad:
    print('  FAIL:', b['url'], b.get('error'))
dates = sorted({r.get('published', '?')[:7] for r in ok})
print('months covered:', ', '.join(dates))
