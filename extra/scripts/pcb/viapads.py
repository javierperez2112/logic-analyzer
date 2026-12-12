"""Vias de plano para los pads de GND (In1) y +3V3 (In2): una via 0,6/0,3 pegada a cada pad (solapada con el borde o unida con una pista corta),
sin invadir cobre de otras redes. viapads.py <sock> <red> [red...] [--go]   (sin --go solo cuenta)"""
import sys, math, json, collections
from kapi import Api, M, enum
from fpmove import get_fps
NM = 1e6
args = [a for a in sys.argv[2:] if not a.startswith('--')]; GO = '--go' in sys.argv
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc)
Pad = M('kiapi.board.types.Pad')
VR, VD, CL = 0.3, 0.15, 0.17            # radio de via, agujero/2, holgura al cobre ajeno (0,15 + margen)
pads = []        # dict(ref, num, net, cx, cy, hx, hy, tht)
for ref, f in fps.items():
    for it in f.definition.items:
        if not it.type_url.endswith('.Pad'): continue
        p = Pad(); it.Unpack(p)
        L = p.pad_stack.copper_layers
        if not L or p.number == '': continue
        sz = L[0].size; w, h = sz.x_nm / NM, sz.y_nm / NM
        ang = p.pad_stack.angle.value_degrees
        if int(round(ang / 90.0)) % 2: w, h = h, w
        dr = p.pad_stack.drill.diameter.x_nm / NM
        pads.append(dict(ref=ref, num=p.number, net=p.net.name, cx=p.position.x_nm / NM, cy=p.position.y_nm / NM, hx=w / 2, hy=h / 2, tht=dr > 0.01,
                         shape=L[0].shape))
print('pads', len(pads))
def rect_dist(x, y, q):
    dx = max(abs(x - q['cx']) - q['hx'], 0); dy = max(abs(y - q['cy']) - q['hy'], 0)
    return math.hypot(dx, dy)
def seg_rect_dist(a, b, q, n=12):
    return min(rect_dist(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, q) for t in range(n + 1))
def edge_ok(x, y, m=0.85):
    if x < m or y < m or x > 100 - m or y > 100 - m: return False
    for qx, qy, sx, sy in ((0, 0, 1, 1), (100, 0, -1, 1), (0, 100, 1, -1), (100, 100, -1, -1)):
        cx, cy = qx + 5 * sx, qy + 5 * sy
        if (x - qx) * sx < 5 and (y - qy) * sy < 5 and math.hypot(x - cx, y - cy) > 5 - m: return False
    return True
vias = []        # (x, y, net)
tracks = []
# cobre ya existente: pistas (todas las capas) y vias, para no pisarlas
exist_t = []; exist_v = []
def _get(k):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items
for a in _get('KOT_PCB_TRACE'):
    t = M('kiapi.board.types.Track')(); a.Unpack(t)
    exist_t.append((t.start.x_nm / NM, t.start.y_nm / NM, t.end.x_nm / NM, t.end.y_nm / NM, t.width.value_nm / NM, t.net.name))
for a in _get('KOT_PCB_VIA'):
    t = M('kiapi.board.types.Via')(); a.Unpack(t)
    exist_v.append((t.position.x_nm / NM, t.position.y_nm / NM, t.net.name))
def pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy)
def seg_seg(a, b, t):
    return min(pt_seg(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8, t[0], t[1], t[2], t[3]) for k in range(9))
done = collections.Counter(); fail = []
grid = collections.defaultdict(list)
for q in pads: grid[(int(q['cx'] // 5), int(q['cy'] // 5))].append(q)
def near(x, y, r=4):
    out = []
    for i in range(int(x // 5) - 1, int(x // 5) + 2):
        for j in range(int(y // 5) - 1, int(y // 5) + 2): out += grid.get((i, j), [])
    return out
def ok_via(x, y, net, own):
    if not edge_ok(x, y): return False
    for q in near(x, y):
        if q is own: continue
        if q['net'] == net and not q['tht']: continue
        if rect_dist(x, y, q) < VR + CL + (0.3 if q['tht'] else 0): return False
    for vx, vy, vn in vias + exist_v:
        if math.hypot(vx - x, vy - y) < 0.85: return False
    for t in exist_t:
        if t[5] == net: continue
        if pt_seg(x, y, t[0], t[1], t[2], t[3]) < VR + CL + t[4] / 2: return False
    return True
def ok_track(a, b, net, own):
    for q in near((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
        if q is own or q['net'] == net: continue
        if seg_rect_dist(a, b, q) < 0.1 + CL: return False
    for t in exist_t:
        if t[5] == net: continue
        if seg_seg(a, b, t) < 0.1 + CL + t[4] / 2: return False
    return True
import os
EXTRAS = [float(x) for x in os.environ.get('VP_EXTRAS', '0.15,0.45,0.8,1.2,1.7').split(',')]
ONLY = set(os.environ.get('VP_ONLY', '').split(',')) - {''}
targets = [q for q in pads if q['net'] in args and (not ONLY or q['ref'] + '.' + q['num'] in ONLY)]
if '--only' in sys.argv:       # solo pads sin conectar segun el ultimo drc.json
    import re
    d = json.load(open('C:/Users/jbplo/AppData/Local/Temp/xt/drc.json')); want = set()
    for u in d['unconnected_items']:
        for it in u['items']:
            m = re.search(r'Pad (\S+) \[([^\]]+)\] of (\S+)', it['description'])
            if m and m.group(2) in args: want.add((m.group(3), m.group(1)))
    targets = [q for q in targets if (q['ref'], q['num']) in want]
    print('objetivo', len(targets))
targets.sort(key=lambda q: (q['cx'], q['cy']))
for q in targets:
    if any(v[2] == q['net'] and math.hypot(v[0] - q['cx'], v[1] - q['cy']) < 0.01 for v in vias + exist_v): continue
    big = q['hx'] > 1.0 and q['hy'] > 1.0 and not q['tht']          # pad de potencia / EP: vias dentro
    if q['tht']:
        continue                                                      # los pines pasantes ya atraviesan los planos
    placed = False
    if big:
        nx, ny = max(1, int(q['hx'] * 2 // 1.4)), max(1, int(q['hy'] * 2 // 1.4))
        for i in range(nx):
            for j in range(ny):
                x = q['cx'] - q['hx'] + (i + .5) * 2 * q['hx'] / nx; y = q['cy'] - q['hy'] + (j + .5) * 2 * q['hy'] / ny
                if ok_via(x, y, q['net'], q): vias.append((x, y, q['net'])); placed = True
        if placed: done[q['net']] += 1; continue
    cands = []
    for ang in range(0, 360, 45):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ext = min(q['hx'] / abs(c) if abs(c) > 1e-6 else 1e9, q['hy'] / abs(s) if abs(s) > 1e-6 else 1e9)
        for extra in EXTRAS:
            r = ext + extra
            cands.append((r, ang, q['cx'] + c * r, q['cy'] + s * r, extra))
    cands.sort()
    for r, ang, x, y, extra in cands:
        if not ok_via(x, y, q['net'], q): continue
        if extra > 0.2:
            # pista desde el borde del pad hasta la via
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); e0 = r - extra
            a = (q['cx'] + c * (e0 - 0.05), q['cy'] + s * (e0 - 0.05))
            if not ok_track(a, (x, y), q['net'], q): continue
            tracks.append((a, (x, y), q['net']))
        vias.append((x, y, q['net'])); placed = True; break
    if placed: done[q['net']] += 1
    else: fail.append((q['ref'], q['num'], q['net'], round(q['cx'], 2), round(q['cy'], 2)))
print('vias', len(vias), 'pistas', len(tracks), dict(done), 'sin sitio', len(fail)); print(fail[:40])
json.dump(dict(vias=vias, tracks=tracks, fail=fail), open('viapads_out.json', 'w'))
if GO:
    gv = M('kiapi.common.commands.GetItems')(); gv.header.document.CopyFrom(doc); gv.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_VIA'))
    old = api.call(gv, 'kiapi.common.commands.GetItemsResponse').items
    V, T = M('kiapi.board.types.Via'), M('kiapi.board.types.Track')
    tpl = V(); old[0].Unpack(tpl)
    ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
    for x, y, n in vias:
        v = V(); v.CopyFrom(tpl); v.ClearField('id'); v.ClearField('parent'); v.position.x_nm, v.position.y_nm = int(round(x * NM)), int(round(y * NM)); v.net.name = n
        ci.items.add().Pack(v)
    for a, b, n in tracks:
        t = T(); t.start.x_nm, t.start.y_nm = int(round(a[0] * NM)), int(round(a[1] * NM)); t.end.x_nm, t.end.y_nm = int(round(b[0] * NM)), int(round(b[1] * NM))
        t.width.value_nm = 200000; t.layer = enum('kiapi.board.types.BoardLayer', 'BL_F_Cu'); t.net.name = n
        ci.items.add().Pack(t)
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
    try:
        r = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
        bad = [x.status.error_message for x in r.created_items if x.status.code != 1]
        print('creados', len(r.created_items), bad[:3]); ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'Vias de plano: ' + ' '.join(args)
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
