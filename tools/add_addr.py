"""봉우리마다 주소(예: 서울 서초구 원지동)를 붙임: OpenStreetMap Nominatim 역지오코딩(1초에 1번 규칙 지킴).
trails/*.json 의 p 항목 [위도, 경도, 이름, 높이] 뒤에 주소를 5번째로 저장. 이미 있으면 건너뜀."""
import json, glob, os, time, urllib.request, urllib.parse
UA = {'User-Agent': 'sangil-trail-app/1.0 (github.com/yujinheop/sangil)', 'Accept-Language': 'ko'}
SHORT = {'서울특별시': '서울', '경기도': '경기', '인천광역시': '인천', '강원특별자치도': '강원', '강원도': '강원', '충청북도': '충북', '충청남도': '충남'}
def addr(lat, lon):
    q = urllib.parse.urlencode({'format': 'jsonv2', 'lat': lat, 'lon': lon, 'zoom': 16, 'addressdetails': 1, 'accept-language': 'ko'})
    for t in range(4):
        try:
            a = json.load(urllib.request.urlopen(urllib.request.Request('https://nominatim.openstreetmap.org/reverse?' + q, headers=UA), timeout=30)).get('address', {})
            prov = a.get('province') or a.get('state') or (a.get('city') if a.get('city', '').endswith('광역시') or a.get('city') == '서울특별시' else '')
            city = a.get('city') if a.get('city') != prov else ''
            gu = a.get('borough') or a.get('county') or ''
            dong = a.get('quarter') or a.get('suburb') or a.get('town') or a.get('village') or a.get('neighbourhood') or ''
            parts = [SHORT.get(prov, prov), city, gu, dong]
            out = []
            for p in parts:
                if p and p not in out: out.append(p)
            return ' '.join(out)
        except Exception as e:
            print('  다시', lat, lon, e, flush=True); time.sleep(5 * (t + 1))
    return ''
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), '..', 'trails', '*.json'))):
    if f.endswith(('index.json', 'info.json')): continue
    d = json.load(open(f, encoding='utf-8')); ch = False
    for p in d['p']:
        if len(p) >= 5 and p[4]: continue
        while len(p) < 4: p.append(0)
        a = addr(p[0], p[1]); time.sleep(1.1)
        if len(p) == 4: p.append(a)
        else: p[4] = a
        ch = True
    if ch:
        open(f, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
        print(os.path.basename(f), [p[2] + ':' + p[4] for p in d['p'][:3]], flush=True)
