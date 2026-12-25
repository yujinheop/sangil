"""산 소개 글을 한국어 위키백과 요약에서 받아 trails/info.json 으로 저장 (CC BY-SA 4.0, 출처 링크 함께 표시).
제목은 tools/mountains.json 의 wiki(없으면 산 이름 앞부분). 동음이의 문서이거나 못 찾으면 '이름 + 지역'으로 검색.
서울·경기 산이 아닌 글은 버림. 이미 받은 산은 다시 받지 않음(--all 이면 모두 다시)."""
import json, os, re, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'sangil-trails/1.0 (https://github.com/yujinheop/sangil; GitHub Actions)', 'Api-User-Agent': 'sangil-trails/1.0 (https://github.com/yujinheop/sangil)'}
REGION = r'서울|경기|남양주|가평|양평|포천|의정부|고양|파주|성남|하남|광주시|용인|수원|안양|의왕|군포|안산시|과천|구리|양주|동두천|연천|시흥|화성|안성|이천'

def get(url):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(20 * (i + 1)); continue
            print('  위키백과 응답', e.code, url[-40:], flush=True)
            if e.code in (403, 404): return None
            time.sleep(10)
        except Exception as e:
            print('  위키백과 오류', e, flush=True); time.sleep(10)
    return None

def summary(t, m):
    js = get('https://ko.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(t.replace(' ', '_'), safe=''))
    time.sleep(2)
    if not js or js.get('type') != 'standard': return None
    ex = (js.get('extract') or '').strip()
    title = js.get('title', t); name = re.split(r'[·(]', m['name'])[0]
    if title != name and not title.startswith(name + ' ('): return None          # 예: '화악산로' 같은 다른 문서 거르기
    towns = [w for w in re.split(r'[\s·]', m['sub']) if w not in ('서울', '경기')]
    prov = '서울특별시' if m['sub'].startswith('서울') else '경기도'
    if not ex or not (any(w in ex for w in towns) or (title == name and prov in ex)): return None   # 같은 이름 다른 지역 산 거르기
    return {'desc': ex[:600], 'title': js.get('title', t),
            'url': js.get('content_urls', {}).get('mobile', {}).get('page') or 'https://ko.wikipedia.org/wiki/' + urllib.parse.quote(t)}

def search(name, sub):
    q = name + ' ' + sub.split()[1].split('·')[0] if len(sub.split()) > 1 else name
    js = get('https://ko.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch=' + urllib.parse.quote(q))
    time.sleep(2)
    return [r['title'] for r in (js or {}).get('query', {}).get('search', []) if r['title'].startswith(name)]

ms = json.load(open('tools/mountains.json', encoding='utf-8'))
out = json.load(open('trails/info.json', encoding='utf-8')) if os.path.exists('trails/info.json') and '--all' not in sys.argv else {}
for m in ms:
    if m['id'] in out and '--check' not in sys.argv: continue
    name = re.split(r'[·(]', m['name'])[0]
    titles = m.get('wiki') or [name]
    if isinstance(titles, str): titles = [titles]
    got = None
    for t in titles:
        got = summary(t, m)
        if got: break
    if not got:
        for t in search(name, m['sub']):
            if t in titles: continue
            got = summary(t, m)
            if got: break
    if got: out[m['id']] = got; print(m['name'], 'OK', got['title'])
    else: print(m['name'], '못 찾음')
json.dump(out, open('trails/info.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('소개 글', len(out), '/', len(ms))
