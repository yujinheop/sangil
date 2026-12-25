"""산 소개 글을 한국어 위키백과 요약에서 받아 trails/info.json 으로 저장 (CC BY-SA 4.0, 출처 링크 함께 표시).
제목은 tools/mountains.json 의 wiki(없으면 산 이름 앞부분). 동음이의 문서이거나 서울·경기 산이 아니면 버림."""
import json, urllib.parse, urllib.request, time, re
ms = json.load(open('tools/mountains.json', encoding='utf-8'))
out = {}
for m in ms:
    titles = m.get('wiki') or [re.split(r'[·(]', m['name'])[0]]
    if isinstance(titles, str): titles = [titles]
    for t in titles:
        url = 'https://ko.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(t.replace(' ', '_'))
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'sangil-trails/1.0 (github.com/yujinheop/sangil)'})
            js = json.load(urllib.request.urlopen(req, timeout=30))
        except Exception as e:
            print(m['name'], t, '없음', e); continue
        ex = (js.get('extract') or '').strip()
        if js.get('type') != 'standard' or not ex or not re.search(r'서울|경기|남양주|가평|양평|포천|의정부|고양|파주|성남|하남|광주|용인|수원|안양|의왕|군포|안산|과천|구리|양주|동두천|연천|시흥|화성|안성|이천', ex):
            print(m['name'], t, '버림:', js.get('type'), ex[:40]); continue
        out[m['id']] = {'desc': ex[:600], 'title': js.get('title', t),
                        'url': js.get('content_urls', {}).get('mobile', {}).get('page') or ('https://ko.wikipedia.org/wiki/' + urllib.parse.quote(t))}
        print(m['name'], 'OK', ex[:50]); break
    time.sleep(1)
json.dump(out, open('trails/info.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('소개 글', len(out), '/', len(ms))
