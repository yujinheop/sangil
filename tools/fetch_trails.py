"""산 목록(tools/mountains.json)의 등산로를 Overpass에서 받아 trails/<id>.json 으로 저장.
GitHub Actions(.github/workflows/trails.yml)에서 실행. 데이터: © OpenStreetMap contributors (ODbL)"""
import json, math, sys, time, urllib.parse, urllib.request
SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter',
           'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']

def query(m):
    d = m['d']; bb = f"{m['lat']-d},{m['lon']-d},{m['lat']+d},{m['lon']+d}"
    return (f'[out:json][timeout:180];(way["highway"~"^(path|footway|track|steps)$"]({bb});'
            f'node["natural"="peak"]({bb});node["highway"="trailhead"]({bb});node["railway"="station"]({bb});'
            f'node["amenity"="place_of_worship"]["name"]({bb}););out geom qt;')

def fetch(q, rounds=2):
    for attempt in range(rounds):
        for s in SERVERS:
            try:
                req = urllib.request.Request(s, data=urllib.parse.urlencode({'data': q}).encode(),
                                             headers={'User-Agent': 'sangil-trails/1.0 (github.com/yujinheop/sangil)'})
                js = json.load(urllib.request.urlopen(req, timeout=100))
                if js.get('elements'): return js
            except Exception as e:
                print('  실패', s, e, flush=True)
            time.sleep(5)
        time.sleep(30)
    raise SystemExit('모든 서버 실패')

def convert(js, lat0):
    coord = {}; peaks = []; heads = []; ways = []
    for e in js['elements']:
        if e['type'] == 'way' and 'geometry' in e:
            for n, g in zip(e['nodes'], e['geometry']):
                if g: coord[n] = (g['lat'], g['lon'])
            ways.append(e['nodes'])
        elif e['type'] == 'node':
            t = e.get('tags', {})
            if t.get('natural') == 'peak':
                try: ele = round(float(str(t.get('ele', '')).replace('m', '').strip()))
                except ValueError: ele = 0
                peaks.append([round(e['lat'], 5), round(e['lon'], 5), t.get('name:ko') or t.get('name', ''), ele])
            elif t.get('name'):
                n = t.get('name:ko') or t['name']
                if t.get('railway') == 'station': n = n if n.endswith('역') else n + '역'
                elif t.get('highway') == 'trailhead': n += ' 입구'
                heads.append([round(e['lat'], 5), round(e['lon'], 5), n])
    cnt = {}
    for w in ways:
        for i, n in enumerate(w): cnt[n] = cnt.get(n, 0) + (2 if i in (0, len(w) - 1) else 1)
    kx = 111320 * math.cos(math.radians(lat0))
    xy = lambda n: (coord[n][1] * kx, coord[n][0] * 110540)
    def dp(pts, tol=2.0):  # 갈림길은 남기고 2m 이내로 곧은 중간 점만 줄임
        if len(pts) < 3: return pts
        a, b = xy(pts[0]), xy(pts[-1]); dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-9
        md, mi = -1, 0
        for i in range(1, len(pts) - 1):
            p = xy(pts[i]); d = abs(dy * (p[0] - a[0]) - dx * (p[1] - a[1])) / L
            if d > md: md, mi = d, i
        if md < tol: return [pts[0], pts[-1]]
        return dp(pts[:mi + 1], tol)[:-1] + dp(pts[mi:], tol)
    idx = {}; N = []; W = []
    for w in ways:
        w = [n for n in w if n in coord]
        if len(w) < 2: continue
        out = []; seg = [w[0]]
        for n in w[1:]:
            seg.append(n)
            if cnt[n] > 1:
                part = dp(seg); out += part if not out else part[1:]; seg = [n]
        if len(seg) > 1:
            part = dp(seg); out += part if not out else part[1:]
        r = []
        for n in out:
            if n not in idx: idx[n] = len(N); N.append([round(coord[n][0], 5), round(coord[n][1], 5)])
            r.append(idx[n])
        W.append(r)
    return {'src': '© OpenStreetMap contributors (ODbL)', 'n': N, 'w': W, 'p': peaks, 'h': heads}

def locate(m):
    """산 이름으로 봉우리를 찾아 가운데를 맞춤(적어 둔 좌표는 대략값). 못 찾으면 적어 둔 좌표 그대로."""
    if m.get('fixed'): return m['lat'], m['lon']
    name = m['name'].split('(')[0]; r = 0.07
    bb = f"{m['lat']-r},{m['lon']-r},{m['lat']+r},{m['lon']+r}"
    try:
        js = fetch(f'[out:json][timeout:60];node["natural"="peak"]["name"="{name}"]({bb});out;', rounds=1)
    except SystemExit:
        return m['lat'], m['lon']
    best = None
    for e in js['elements']:
        dd = math.hypot(e['lat'] - m['lat'], (e['lon'] - m['lon']) * 0.79)
        if best is None or dd < best[0]: best = (dd, e['lat'], e['lon'])
    if best and best[0] < 0.06:
        print(f"  봉우리 찾음: {best[1]:.4f},{best[2]:.4f}", flush=True)
        return round(best[1], 4), round(best[2], 4)
    return m['lat'], m['lon']

import os, subprocess
def save_and_push(index):
    json.dump(index, open('trails/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    sh = lambda c: subprocess.run(c, shell=True)
    sh('git add trails && git commit -q -m "등산로 데이터 중간 저장" && git pull -q --rebase && git push -q')

if __name__ == '__main__':
    os.makedirs('trails', exist_ok=True)
    ms = json.load(open('tools/mountains.json', encoding='utf-8'))
    args = sys.argv[1:]; force = '--all' in args; only = {a for a in args if a != '--all'}
    old = {}
    if os.path.exists('trails/index.json'):
        old = {x['id']: x for x in json.load(open('trails/index.json', encoding='utf-8'))}
    index = []; failed = []; done = 0
    for m in ms:
        f = f"trails/{m['id']}.json"
        if os.path.exists(f) and m['id'] not in old and not force:   # 앞선 작업이 받아 둔 파일(목록에만 없음)은 그대로 씀
            old[m['id']] = {'lat': m['lat'], 'lon': m['lon']}
        todo = (force or not os.path.exists(f)) and (not only or m['id'] in only)
        if todo:
            print(m['name'], flush=True)
            try:
                if m.get('fixed') or not old.get(m['id']): lat, lon = locate(m)
                else: lat, lon = old[m['id']]['lat'], old[m['id']]['lon']
                q = dict(m, lat=lat, lon=lon)
                d = convert(fetch(query(q)), lat)
                json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
                print(f"  길 {len(d['w'])}개, 점 {len(d['n'])}개, 봉우리 {len(d['p'])}곳, 출발지 {len(d['h'])}곳", flush=True)
                old[m['id']] = {'lat': lat, 'lon': lon}
                done += 1
                time.sleep(10)
            except SystemExit as e:
                print('  건너뜀:', e, flush=True); failed.append(m['name'])
        if os.path.exists(f) and m['id'] in old:
            index.append({'id': m['id'], 'name': m['name'], 'sub': m['sub'], 'lat': old[m['id']]['lat'],
                          'lon': old[m['id']]['lon'], 'r': round(m['d'] * 111000 * 0.9), 'kb': round(os.path.getsize(f) / 1024)})
        if todo and os.environ.get('CI') and done and done % 5 == 0: save_and_push(index)   # 5곳마다 중간 저장
    json.dump(index, open('trails/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('완료', len(index), '곳', '실패:', failed)
