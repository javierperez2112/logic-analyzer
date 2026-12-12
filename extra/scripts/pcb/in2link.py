"""in2link.py <sock> <ancho> RED [RED...] [--go]: une por In2 las vias de cada red (MST + A* en rejilla de 0,1 mm, 8 direcciones) esquivando vias,
pads pasantes y pistas de In2 de otras redes. Pistas en In2.Cu. Solo une vias (los pads sin via no se tocan)."""
import sys, math, heapq, collections
from kapi import Api, M, enum
NM = 1e6
api = Api(sys.argv[1]); W = float(sys.argv[2]); nets = [a for a in sys.argv[3:] if not a.startswith('--')]; GO = '--go' in sys.argv
doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
def get(k):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items
IN2 = enum('kiapi.board.types.BoardLayer', 'BL_In2_Cu')
vias, tr = [], []
for a in get('KOT_PCB_VIA'):
    v = M('kiapi.board.types.Via')(); a.Unpack(v); vias.append((v.position.x_nm / NM, v.position.y_nm / NM, v.net.name, v.pad_stack.drill.diameter.x_nm / NM))
for a in get('KOT_PCB_TRACE'):
    t = M('kiapi.board.types.Track')(); a.Unpack(t)
    if t.layer == IN2: tr.append((t.start.x_nm / NM, t.start.y_nm / NM, t.end.x_nm / NM, t.end.y_nm / NM, t.width.value_nm / NM, t.net.name))
thts = []
from fpmove import get_fps
Pad = M('kiapi.board.types.Pad')
for ref, f in get_fps(api, doc).items():
    for it in f.definition.items:
        if it.type_url.endswith('.Pad'):
            p = Pad(); it.Unpack(p)
            if p.pad_stack.drill.diameter.x_nm > 0:
                L = p.pad_stack.copper_layers[0].size
                thts.append((p.position.x_nm / NM, p.position.y_nm / NM, max(L.x_nm, L.y_nm) / NM / 2, p.net.name))
H = 0.1; N = 1000
CL = 0.17
def seg_d(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy)
def blocked_fn(net):
    obs = []   # (x, y, r) circulos
    for x, y, n, d in vias:
        if n != net: obs.append((x, y, 0.3 + CL + W / 2))
    for x, y, r, n in thts:
        if n != net: obs.append((x, y, r + CL + W / 2))
    segs = [(t[0], t[1], t[2], t[3], t[4] / 2 + CL + W / 2) for t in tr if t[5] != net]
    cell = collections.defaultdict(list)
    for o in obs:
        for i in range(int((o[0] - o[2]) // 2), int((o[0] + o[2]) // 2) + 1):
            for j in range(int((o[1] - o[2]) // 2), int((o[1] + o[2]) // 2) + 1): cell[(i, j)].append(('c', o))
    for s in segs:
        for i in range(int((min(s[0], s[2]) - s[4]) // 2), int((max(s[0], s[2]) + s[4]) // 2) + 1):
            for j in range(int((min(s[1], s[3]) - s[4]) // 2), int((max(s[1], s[3]) + s[4]) // 2) + 1): cell[(i, j)].append(('s', s))
    def blocked(i, j):
        x, y = i * H, j * H
        if x < 1 or y < 1 or x > 99 or y > 99: return True
        for k, o in cell.get((int(x // 2), int(y // 2)), []):
            if k == 'c':
                if math.hypot(o[0] - x, o[1] - y) < o[2]: return True
            elif seg_d(x, y, *o[:4]) < o[4]: return True
        return False
    return blocked
new = []
for net in nets:
    nv = [(x, y) for x, y, n, d in vias if n == net]
    own = [t for t in tr if t[5] == net]
    if len(nv) < 2: continue
    # componentes: vias unidas por pistas propias de In2
    par = list(range(len(nv)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    def on_seg(p, t): return seg_d(p[0], p[1], t[0], t[1], t[2], t[3]) < 0.06
    # union de vias que tocan una misma pista; pistas se encadenan por extremos
    segcomp = list(range(len(own)))
    def g(a):
        while segcomp[a] != a: segcomp[a] = segcomp[segcomp[a]]; a = segcomp[a]
        return a
    for i, a in enumerate(own):
        for j in range(i):
            b = own[j]
            if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 0.06 for p in ((a[0], a[1]), (a[2], a[3])) for q in ((b[0], b[1]), (b[2], b[3]))): segcomp[g(i)] = g(j)
    for i, p in enumerate(nv):
        for k, t in enumerate(own):
            if on_seg(p, t):
                for j, q in enumerate(nv):
                    if j != i and any(on_seg(q, own[m]) and g(m) == g(k) for m in range(len(own))): par[f(i)] = f(j)
    comps = collections.defaultdict(list)
    for i in range(len(nv)): comps[f(i)].append(nv[i])
    print(net, 'vias', len(nv), 'componentes', len(comps))
    blocked = blocked_fn(net)
    groups = list(comps.values())
    # Prim sobre grupos: une el grupo mas cercano al conjunto conectado
    conn = groups[0]; rest = groups[1:]
    while rest:
        best = None
        for gi, gp in enumerate(rest):
            for a in conn:
                for b in gp:
                    d = math.hypot(a[0] - b[0], a[1] - b[1])
                    if best is None or d < best[0]: best = (d, gi, a, b)
        d, gi, a, b = best
        # A* de a a b
        s = (round(a[0] / H), round(a[1] / H)); e = (round(b[0] / H), round(b[1] / H))
        pq = [(0, 0, s)]; came = {s: None}; cost = {s: 0}; found = False
        SQ = math.sqrt(2)
        while pq:
            _, c, u = heapq.heappop(pq)
            if u == e: found = True; break
            if c > cost[u]: continue
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                v = (u[0] + di, u[1] + dj)
                if abs(v[0] - e[0]) + abs(v[1] - e[1]) > 0 and blocked(*v) and math.hypot(v[0] * H - a[0], v[1] * H - a[1]) > 0.7: continue
                nc = c + (SQ if di and dj else 1)
                if (came[u] is not None and (u[0] - came[u][0], u[1] - came[u][1]) != (di, dj)): nc += 0.6
                if v not in cost or nc < cost[v]:
                    cost[v] = nc; came[v] = u
                    heapq.heappush(pq, (nc + math.hypot(v[0] - e[0], v[1] - e[1]), nc, v))
        if not found:
            print('  sin camino', a, b); rest.pop(gi); continue
        path = []; u = e
        while u is not None: path.append(u); u = came[u]
        path.reverse()
        # compactar en segmentos rectos
        pts = [path[0]]
        for i in range(1, len(path) - 1):
            if (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]) != (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]): pts.append(path[i])
        pts.append(path[-1])
        P = [(a[0], a[1])] + [(p[0] * H, p[1] * H) for p in pts[1:-1]] + [(b[0], b[1])]
        L = sum(math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(len(P) - 1))
        print('  enlace', a, '->', b, 'largo %.1f' % L, 'tramos', len(P) - 1)
        for i in range(len(P) - 1):
            new.append((P[i], P[i + 1], net)); tr.append((P[i][0], P[i][1], P[i + 1][0], P[i + 1][1], W, net))
        conn += rest.pop(gi)
if GO and new:
    T = M('kiapi.board.types.Track')
    ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
    for a, b, n in new:
        t = T(); t.start.x_nm, t.start.y_nm = int(round(a[0] * NM)), int(round(a[1] * NM)); t.end.x_nm, t.end.y_nm = int(round(b[0] * NM)), int(round(b[1] * NM))
        t.width.value_nm = int(W * NM); t.layer = IN2; t.net.name = n
        ci.items.add().Pack(t)
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
    try:
        r = api.call(ci, 'kiapi.common.commands.CreateItemsResponse'); bad = [x.status for x in r.created_items if x.status.code != 1]; print('creadas', len(r.created_items), 'errores', bad[:3]); ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'Enlaces In2'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
