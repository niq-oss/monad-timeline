"""读 posts/ 里的每个 json，抓推文正文和图片，写成 ours.json 给页面用。"""
import html, json, pathlib, re, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
LINK = re.compile(r'(?:x|twitter)\.com/(\w{1,20})/status/(\d{8,20})')

def fetch(user, tid):
    for k in range(3):
        try:
            req = urllib.request.Request(
                f'https://cdn.syndication.twimg.com/tweet-result?id={tid}&token=a',
                headers={'User-Agent': 'Mozilla/5.0'})
            j = json.load(urllib.request.urlopen(req, timeout=20))
            if 'text' not in j:
                break
            text = j['text']
            for m in (j.get('entities') or {}).get('media') or []:
                text = text.replace(m['url'], '')
            for m in (j.get('entities') or {}).get('urls') or []:
                text = text.replace(m['url'], m.get('expanded_url') or m['url'])
            return {'id': tid, 'u': j['user']['screen_name'], 't': j['created_at'][:16].replace('T', ' '),
                    'x': html.unescape(text).strip(), 'l': j.get('favorite_count'), 'rp': j.get('conversation_count'),
                    'long': bool(j.get('note_tweet')),
                    'm': [{'t': m['type'], 's': m['media_url_https']} for m in j.get('mediaDetails') or []]}
        except Exception as e:
            print('retry', tid, e)
            time.sleep(2 * (k + 1))
    return {'id': tid, 'u': user, 'miss': True, 'm': []}

posts = []
for f in sorted((ROOT / 'posts').glob('*.json')):
    try:
        d = json.loads(f.read_text())
        links = d['links'] if isinstance(d['links'], list) else [d['links']]
        found = list(dict.fromkeys(m for s in links for m in LINK.findall(s)))
        if not found:
            raise ValueError('没有找到推文链接')
        posts.append({'monad': str(d.get('monad') or ''), 'note': str(d.get('note') or ''),
                      'file': f.name, 'tweets': [fetch(u, i) for u, i in found]})
    except Exception as e:
        print(f'::warning file=posts/{f.name}::这个文件读不了，先跳过：{e}')
(ROOT / 'ours.json').write_text(json.dumps(posts, ensure_ascii=False))
print(len(posts), 'posts')
