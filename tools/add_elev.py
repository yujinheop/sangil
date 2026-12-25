"""등산로 점마다 높이(m)를 붙임: AWS 공개 지형 타일(Terrarium, SRTM 30m 기반)에서 읽어 trails/*.json 의 "e" 에 저장.
난이도·오르막 반영 예상 시간 계산에 씀. 이미 "e" 가 있으면 건너뜀(--all 이면 다시)."""
import json, math, glob, io, sys, os, urllib.request
from PIL import Image
Z = 13; CACHE = {}
def tile(x, y):
    k = (x, y)
    if k not in CACHE:
        u = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png'
        for t in range(4):
            try:
                CACHE[k] = Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=30).read())).convert('RGB').load(); break
            except Exception as e:
                print('  다시', u, e, flush=True)
        else: raise SystemExit('지형 타일 실패')
    return CACHE[k]
def px(x, y):
    tx, ty = int(x // 256), int(y // 256); r, g, b = tile(tx, ty)[int(x) % 256, int(y) % 256]
    return r * 256 + g + b / 256 - 32768
def elev(lat, lon):
    n = 2 ** Z * 256
    x = (lon + 180) / 360 * n - 0.5
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n - 0.5
    x0, y0 = math.floor(x), math.floor(y); fx, fy = x - x0, y - y0
    a = px(x0, y0) * (1 - fx) + px(x0 + 1, y0) * fx; b = px(x0, y0 + 1) * (1 - fx) + px(x0 + 1, y0 + 1) * fx
    return a * (1 - fy) + b * fy
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), '..', 'trails', '*.json'))):
    if f.endswith(('index.json', 'info.json')): continue
    d = json.load(open(f, encoding='utf-8'))
    if 'e' in d and '--all' not in sys.argv: continue
    d['e'] = [max(0, round(elev(la, lo))) for la, lo in d['n']]
    s = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    open(f, 'w', encoding='utf-8').write(s)
    print(os.path.basename(f), len(d['n']), '점', min(d['e']), '~', max(d['e']), 'm', flush=True)
