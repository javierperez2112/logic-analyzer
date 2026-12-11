"""Put every reference designator on F.SilkS next to its part, clear of courtyards, pads and other references.

Reference: F.SilkS, 1.0 mm high, 0.15 mm line, 0 deg (90 deg only where 0 deg finds no room), centred.
Value: F.Fab, 1.0 mm, 0.15 mm, at the part's centre.
Candidates are tried around the courtyard box (above, below, right, left, then corners, then farther out);
the first that keeps the text box clear of every courtyard, pad and placed reference wins.
Usage: place_refs.py <sock> [--dry]
"""
import sys, os, json
from kapi import Api, M, enum
from fpmove import shift

NM = 1_000_000
H, LW = 1.0, 0.15
CW = 0.72          # advance per character of KiCad's stroke font at 1 mm (approx, plus margin)
CLR = 0.15         # clearance from text box to courtyards, pads and other texts


def tbox(cx, cy, text, rot):
    w = len(text) * CW + LW; h = H + LW
    if rot == 90:
        w, h = h, w
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def hit(a, b, c=CLR):
    return not (a[2] + c <= b[0] or b[2] + c <= a[0] or a[3] + c <= b[1] or b[3] + c <= a[1])


def main():
    sock = sys.argv[1]; dry = '--dry' in sys.argv
    only = set(sys.argv[sys.argv.index('--only') + 1:]) if '--only' in sys.argv else None
    api = Api(sock)
    doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
    L = lambda n: enum('kiapi.board.types.BoardLayer', n)
    CRT, SILK, FAB = L('BL_F_CrtYd'), L('BL_F_SilkS'), L('BL_F_Fab')
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
    r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
    FI, S, P = M('kiapi.board.types.FootprintInstance'), M('kiapi.board.types.BoardGraphicShape'), M('kiapi.board.types.Pad')
    fps, crt, pads = [], {}, []
    for a in r.items:
        f = FI(); a.Unpack(f); ref = f.reference_field.text.text.text
        xs, ys = [], []
        for it in f.definition.items:
            if it.type_url.endswith('BoardGraphicShape'):
                s = S(); it.Unpack(s)
                if s.layer != CRT:
                    continue
                sh = s.shape
                if sh.HasField('rectangle'):
                    for p in (sh.rectangle.top_left, sh.rectangle.bottom_right):
                        xs.append(p.x_nm); ys.append(p.y_nm)
                elif sh.HasField('segment'):
                    for p in (sh.segment.start, sh.segment.end):
                        xs.append(p.x_nm); ys.append(p.y_nm)
                elif sh.HasField('polygon'):
                    for poly in sh.polygon.polygons:
                        for n in poly.outline.nodes:
                            xs.append(n.point.x_nm); ys.append(n.point.y_nm)
                elif sh.HasField('circle'):
                    c, e = sh.circle.center, sh.circle.radius_point
                    rr = ((c.x_nm - e.x_nm) ** 2 + (c.y_nm - e.y_nm) ** 2) ** 0.5
                    xs += [c.x_nm - rr, c.x_nm + rr]; ys += [c.y_nm - rr, c.y_nm + rr]
                elif sh.HasField('arc'):
                    for p in (sh.arc.start, sh.arc.mid, sh.arc.end):
                        xs.append(p.x_nm); ys.append(p.y_nm)
            elif it.type_url.endswith('.Pad'):
                p = P(); it.Unpack(p)
                sz = None
                for cl in p.pad_stack.copper_layers:
                    sz = cl.size; break
                hx = (sz.x_nm if sz else 1e6) / 2 / NM; hy = (sz.y_nm if sz else 1e6) / 2 / NM
                hx = hy = max(hx, hy)   # pad may be rotated: use the larger half-size both ways
                px, py = p.position.x_nm / NM, p.position.y_nm / NM
                pads.append((ref, (px - hx, py - hy, px + hx, py + hy)))
        if xs:
            crt[ref] = (min(xs) / NM, min(ys) / NM, max(xs) / NM, max(ys) / NM)
        else:
            crt[ref] = (f.position.x_nm / NM - 0.5, f.position.y_nm / NM - 0.5, f.position.x_nm / NM + 0.5, f.position.y_nm / NM + 0.5)
        fps.append(f)
    obstacles = [(ref, b) for ref, b in crt.items()] + pads
    placed = []
    upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
    fails = []; nudged = []
    padmap = {}
    for o, pb in pads:
        padmap.setdefault(o, []).append(pb)
    own_pads = lambda r_: padmap.get(r_, [])

    def find(ref, b, obstacles, placed):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        tw = len(ref) * CW + LW; th = H + LW
        rr = 90 if vert.get(ref) else 0
        if rr:
            tw, th = th, tw
        for gap in (0.2, 0.6, 1.2):
            cands = [
                (cx, b[1] - gap - th / 2), (cx, b[3] + gap + th / 2),
                (b[2] + gap + tw / 2, cy), (b[0] - gap - tw / 2, cy),
                (b[0] + tw / 2, b[1] - gap - th / 2), (b[2] - tw / 2, b[1] - gap - th / 2),
                (b[0] + tw / 2, b[3] + gap + th / 2), (b[2] - tw / 2, b[3] + gap + th / 2),
            ]
            for x, y in cands:
                tb = tbox(x, y, ref, rr)
                if any(hit(tb, ob) for _, ob in obstacles) or any(hit(tb, pb) for pb in placed):
                    continue
                return (x, y, rr, tb)
        return None
    # big parts first: they have the fewest good spots next to them
    vert = {f.reference_field.text.text.text: int(round(f.orientation.value_degrees)) % 180 == 90 for f in fps}
    if only is not None:
        for f in fps:
            r_ = f.reference_field.text.text.text
            if r_ not in only:
                p_ = f.reference_field.text.text.position
                placed.append(tbox(p_.x_nm / NM, p_.y_nm / NM, r_, 90 if vert[r_] else 0))
        fps = [f for f in fps if f.reference_field.text.text.text in only]
    fps.sort(key=lambda f: -((crt[f.reference_field.text.text.text][2] - crt[f.reference_field.text.text.text][0]) *
                             (crt[f.reference_field.text.text.text][3] - crt[f.reference_field.text.text.text][1])))
    for f in fps:
        ref = f.reference_field.text.text.text
        b = crt[ref]; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        tw = len(ref) * CW + LW; th = H + LW
        best = find(ref, b, obstacles, placed)
        if not best and only is None and len(own_pads(ref)) <= 4:
            # nudge the small part: spiral up to 3 mm, keeping its courtyard clear of others
            others = [(o, ob) for o, ob in obstacles if o != ref]
            for rad in (0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0):
                for k in range(16):
                    import math
                    dx, dy = rad * math.cos(k * math.pi / 8), rad * math.sin(k * math.pi / 8)
                    nb = (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)
                    if any(hit(nb, ob, 0.05) for o, ob in others if o in crt and ob == crt[o]) or any(hit(nb, pb, 0.05) for pb in placed):
                        continue
                    trial = find(ref, nb, others + [(ref, nb)], placed)
                    if trial:
                        shift(f, int(round(dx * NM)), int(round(dy * NM)))
                        crt[ref] = nb
                        obstacles[:] = [(o, ob) for o, ob in obstacles if o != ref] + [(ref, nb)] +                             [(ref, (q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy)) for q in own_pads(ref)]
                        b = nb; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                        best = trial; nudged.append(ref); break
                if best:
                    break
        if not best:
            fails.append(ref)
            th = H + LW
            x, y, rot = cx, b[1] - 0.2 - th / 2, 0
            best = (x, y, rot, tbox(x, y, ref, rot))
        placed.append(best[3])
        t = f.reference_field.text
        t.layer = SILK
        tt = t.text
        tt.position.x_nm, tt.position.y_nm = int(round(best[0] * NM)), int(round(best[1] * NM))
        tt.attributes.size.x_nm = tt.attributes.size.y_nm = int(H * NM)
        tt.attributes.stroke_width.value_nm = int(LW * NM)
        tt.attributes.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', 'HA_CENTER')
        tt.attributes.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
        tt.attributes.visible = True
        tt.attributes.keep_upright = True
        f.reference_field.visible = True
        v = f.value_field.text
        v.layer = FAB
        vt = v.text
        vt.position.x_nm, vt.position.y_nm = int(round(cx * NM)), int(round(cy * NM))
        vt.attributes.size.x_nm = vt.attributes.size.y_nm = int(H * NM)
        vt.attributes.stroke_width.value_nm = int(LW * NM)
        vt.attributes.angle.value_degrees = 0
        vt.attributes.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', 'HA_CENTER')
        vt.attributes.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
        vt.attributes.visible = True
        f.value_field.visible = True
        upd.items.add().Pack(f)
    rot90 = sum(1 for p in placed if (p[2] - p[0]) < (p[3] - p[1]))
    print('refs', len(placed), 'a 90 grados', rot90, 'corridos', nudged, 'sin lugar', fails)
    if dry:
        return
    bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        res = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse')
        bad = [x.status for x in res.updated_items if x.status.code != 1]
        print('updated', len(res.updated_items), 'errors', bad[:3])
        ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = 'Referencias en F.SilkS junto a cada parte; valores en F.Fab'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')


if __name__ == '__main__':
    main()
