"""Crea en la placa abierta (IPC) todos los footprints del netlist, agrupados por funcion.

Uso: python place_board.py <api.sock> <netlist> [--dry]
- Cada footprint sale de su libreria (GetItemsFromLibrary), con nets, campos (MPN, Manufacturer, LCSC),
  ruta de simbolo, DNP y exclusion de BOM.
- Grupos: region fija en la placa; ICs y conectores en posiciones relativas; pasivos al lado del pin
  del IC con el que comparten red (el mas cercano en el esquematico), sin superponer courtyards.
- Rectangulo de cada grupo en User.Drawings y nombre en User.Comments.
Los footprints se crean a 0 grados; las rotaciones se aplican despues (rot_plan.json) con kicad_edit.
"""
import sys, os, json, math, re, glob
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from sexp import parse
from kapi import Api, M, enum
from xform import translate

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'boards', 'instrumento'))
NM = 1000000
POWER = {'GND', '+3V3', '+3V3A', '+5V', '+5VA', '-5VA', 'DVDD', 'V+', 'VBUS', 'VIO', 'VREF'}

# ------------------------------------------------------------------ netlist
def F(n, k):
    return [c for c in n if isinstance(c, list) and c and c[0] == k]


def load_netlist(path):
    t = parse(open(path, encoding='utf8').read())
    comps = {}
    for c in F(F(t, 'components')[0], 'comp'):
        ref = F(c, 'ref')[0][1]
        fields = {}
        for fl in F(F(c, 'fields')[0], 'field') if F(c, 'fields') else []:
            nm = F(fl, 'name')[0][1]
            fields[nm] = fl[2] if len(fl) > 2 and not isinstance(fl[2], list) else ''
        props = {F(p, 'name')[0][1]: (F(p, 'value')[0][1] if F(p, 'value') else '') for p in F(c, 'property')}
        sp = F(c, 'sheetpath')[0]
        comps[ref] = dict(ref=ref, value=F(c, 'value')[0][1], fp=F(c, 'footprint')[0][1], fields=fields,
                          props=props, sheet=F(sp, 'names')[0][1], sheet_ts=F(sp, 'tstamps')[0][1],
                          ts=F(c, 'tstamps')[0][1],
                          desc=(F(F(c, 'libsource')[0], 'description') or [[0, '']])[0][1])
    pinnet = {}
    for n in F(F(t, 'nets')[0], 'net'):
        name = F(n, 'name')[0][1]
        for x in F(n, 'node'):
            pinnet[(F(x, 'ref')[0][1], F(x, 'pin')[0][1])] = name
    return comps, pinnet


def sch_positions():
    """ref -> (sheetfile, x, y) from the schematic files (instances give the refs)."""
    pos = {}
    for f in glob.glob(os.path.join(PROJ, '*.kicad_sch')):
        t = parse(open(f, encoding='utf8').read())
        for s in F(t, 'symbol'):
            at = F(s, 'at')
            if not at:
                continue
            for inst in F(s, 'instances'):
                for pr in F(inst, 'project'):
                    for p in F(pr, 'path'):
                        r = F(p, 'reference')
                        if r:
                            pos[r[0][1]] = (os.path.basename(f), float(at[0][1]), float(at[0][2]))
    return pos


# ------------------------------------------------------------------ groups
GROUPS = [  # name, region (x0, y0, x1, y1) mm
    ('CH1', 'Canal CH1', (0, 0, 49, 31)),
    ('CH2', 'Canal CH2', (0, 32, 49, 63)),
    ('GEN', 'Generador', (0, 64, 49, 100)),
    ('ADC', 'ADC1, ADC2 y referencias', (50, 0, 76, 40)),
    ('TRG', 'Disparo y referencias (AiP3202, MCP4728)', (50, 41, 76, 56)),
    ('MCU', 'MCU (RP2350B, flash, PSRAM, cristal)', (50, 57, 77, 86)),
    ('SWD', 'SWD y botones', (50, 87, 63, 100)),
    ('USB', 'USB-C y proteccion', (63, 87, 79, 100)),
    ('LA', 'Analizador logico (J_LA, ESD, 74LVC8T245)', (77, 0, 100, 47)),
    ('EXP', 'Expansor I2C y LEDs', (78, 48, 100, 63)),
    ('PWR', 'Alimentacion (LDO, LM2776, V+ con INA226)', (78, 64, 100, 100)),
]

# main parts: ref -> (group, dx, dy, rot) relative to the group's region corner (x0, y0)
MAIN = {
    # canal: BNC on the left edge, barrel out of the board (rot 270), chain to the right
    'J101': ('CH1', 13.5, 15.5, 270), 'JP101': ('CH1', 18.5, 4.0, 0), 'D101': ('CH1', 25.0, 22.0, 0),
    'U101': ('CH1', 28.0, 13.0, 0), 'U103': ('CH1', 39.0, 13.0, 0), 'U102': ('CH1', 40.0, 25.0, 0),
    'J201': ('CH2', 13.5, 15.5, 270), 'JP201': ('CH2', 18.5, 4.0, 0), 'D201': ('CH2', 25.0, 22.0, 0),
    'U201': ('CH2', 28.0, 13.0, 0), 'U203': ('CH2', 39.0, 13.0, 0), 'U202': ('CH2', 40.0, 25.0, 0),
    'J701': ('GEN', 13.5, 18.0, 270), 'D701': ('GEN', 18.5, 6.0, 0), 'U702': ('GEN', 23.0, 18.0, 0),
    'U701': ('GEN', 38.0, 18.0, 0), 'J702': ('GEN', 20.0, 31.0, 90),
    'U601': ('ADC', 7.0, 11.0, 0), 'U602': ('ADC', 19.0, 11.0, 0), 'U603': ('ADC', 13.0, 30.0, 0),
    'TP601': ('ADC', 2.0, 30.0, 0), 'TP602': ('ADC', 24.0, 30.0, 0),
    'U604': ('TRG', 6.0, 7.0, 0), 'U605': ('TRG', 18.0, 7.0, 0),
    'U301': ('MCU', 13.0, 14.0, 0), 'U303': ('MCU', 4.0, 5.0, 0), 'U304': ('MCU', 4.0, 23.0, 0),
    'Y301': ('MCU', 23.0, 25.0, 0), 'L301': ('MCU', 23.0, 4.0, 0),
    'J302': ('SWD', 3.0, 6.0, 0), 'SW301': ('SWD', 9.0, 3.5, 0), 'SW302': ('SWD', 9.0, 10.0, 0),
    'J301': ('USB', 11.0, 8.5, 0), 'U302': ('USB', 3.0, 4.0, 0),
    'J501': ('LA', 17.5, 9.0, 0), 'U506': ('LA', 9.0, 12.0, 0), 'U507': ('LA', 9.0, 33.0, 0),
    'JP501': ('LA', 20.0, 41.0, 90),
    'U305': ('EXP', 8.0, 7.5, 0),
    'U401': ('PWR', 4.0, 4.0, 0), 'U402': ('PWR', 14.0, 4.0, 0), 'U403': ('PWR', 4.0, 14.0, 0),
    'U404': ('PWR', 14.0, 15.0, 0), 'U405': ('PWR', 14.0, 25.0, 0), 'F401': ('PWR', 4.0, 25.0, 90),
}


def group_of(c, pinnet, comps, spos=None):
    r, sh = c['ref'], c['sheet']
    if r in MAIN:
        return MAIN[r][0]
    allnets = {n for (rr, p), n in pinnet.items() if rr == r}
    if spos and r in spos and allnets <= POWER and sh in ('/ADC y disparo/', '/MCU y USB/'):
        # decoupling / power-only part: group of the nearest main part on the same sheet that shares a net
        me = spos[r]
        best = None
        for m, (g, dx, dy, rot) in MAIN.items():
            if m in spos and spos[m][0] == me[0] and any(pinnet.get((m, p)) in allnets - {'GND'} for (mm, p) in pinnet if mm == m):
                d = math.hypot(spos[m][1] - me[1], spos[m][2] - me[2])
                if best is None or d < best[0]:
                    best = (d, g)
        if best:
            return best[1]
    if sh == '/Canal CH1/':
        return 'CH1'
    if sh == '/Canal CH2/':
        return 'CH2'
    if sh == '/Generador/':
        return 'GEN'
    if sh == '/Alimentación/':
        return 'PWR'
    if sh == '/Analizador lógico/':
        return 'LA'
    nets = {n for (rr, p), n in pinnet.items() if rr == r and n not in POWER}
    def touches(refs):
        return any(pinnet.get((x, p)) in nets for x in refs for (xx, p) in pinnet if xx == x)
    if sh == '/ADC y disparo/':
        return 'TRG' if touches(['U604', 'U605']) else 'ADC'
    if sh == '/MCU y USB/':
        if touches(['J301', 'U302']):
            return 'USB'
        if touches(['SW301', 'SW302', 'J302']) and not r.startswith('C'):
            return 'SWD'
        if touches(['U305']) or r in ('D301', 'D302'):
            return 'EXP'
        return 'MCU'
    return 'MCU'


# ------------------------------------------------------------------ geometry
def rot_pt(x, y, rot):
    a = math.radians(rot)
    # KiCad: positive rotation is counter-clockwise on screen (y down)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


def bbox_rot(b, rot):
    pts = [rot_pt(x, y, rot) for x in (b[0], b[2]) for y in (b[1], b[3])]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


class Lib:
    def __init__(self, api, doc):
        self.api, self.doc, self.defs = api, doc, {}

    def get(self, fpid):
        if fpid in self.defs:
            return self.defs[fpid]
        g = M('kiapi.common.commands.GetItemsFromLibrary')()
        g.type = enum('kiapi.common.types.LibraryType', 'LT_FOOTPRINT')
        g.document.CopyFrom(self.doc)
        lib, name = fpid.split(':')
        i = g.item_ids.add(); i.library_nickname = lib; i.entry_name = name
        r = self.api.call(g, 'kiapi.common.commands.GetItemsResponse')
        d = M('kiapi.board.types.Footprint')(); r.items[0].Unpack(d)
        pads, crt = {}, []
        Pad, Shape = M('kiapi.board.types.Pad'), M('kiapi.board.types.BoardGraphicShape')
        CRT = enum('kiapi.board.types.BoardLayer', 'BL_F_CrtYd')
        for a in d.items:
            if a.type_url.endswith('.Pad'):
                p = Pad(); a.Unpack(p)
                pads.setdefault(p.number, []).append((p.position.x_nm / NM, p.position.y_nm / NM))
            elif a.type_url.endswith('.BoardGraphicShape'):
                s = Shape(); a.Unpack(s)
                if s.layer == CRT:
                    g2 = s.shape
                    for fld in ('segment', 'rectangle', 'circle', 'arc', 'polygon'):
                        if g2.HasField(fld):
                            v = getattr(g2, fld)
                            if fld == 'segment':
                                crt += [(v.start.x_nm, v.start.y_nm), (v.end.x_nm, v.end.y_nm)]
                            elif fld == 'rectangle':
                                crt += [(v.top_left.x_nm, v.top_left.y_nm), (v.bottom_right.x_nm, v.bottom_right.y_nm)]
                            elif fld == 'circle':
                                rr = math.hypot(v.radius_point.x_nm - v.center.x_nm, v.radius_point.y_nm - v.center.y_nm)
                                crt += [(v.center.x_nm - rr, v.center.y_nm - rr), (v.center.x_nm + rr, v.center.y_nm + rr)]
                            elif fld == 'arc':
                                crt += [(v.start.x_nm, v.start.y_nm), (v.mid.x_nm, v.mid.y_nm), (v.end.x_nm, v.end.y_nm)]
                            elif fld == 'polygon':
                                for pw in v.polygons:
                                    crt += [(n.point.x_nm, n.point.y_nm) for n in pw.outline.nodes]
        if crt:
            bb = (min(p[0] for p in crt) / NM, min(p[1] for p in crt) / NM, max(p[0] for p in crt) / NM, max(p[1] for p in crt) / NM)
        else:
            pp = [q for v in pads.values() for q in v]
            bb = (min(p[0] for p in pp) - 1, min(p[1] for p in pp) - 1, max(p[0] for p in pp) + 1, max(p[1] for p in pp) + 1)
        self.defs[fpid] = (d, pads, bb)
        return self.defs[fpid]


STD = 'C:/Users/jbplo/AppData/Local/Backplane/kicad/10.99.0-bp.13.5/share/kicad/footprints'
_MF = {}


def modfields(fpid):
    """Reference/Value text of the library .kicad_mod: name -> (x, y, rot, layer, size, thickness, hidden)."""
    if fpid in _MF:
        return _MF[fpid]
    lib, name = fpid.split(':')
    path = os.path.join(PROJ, 'instrumento.pretty', name + '.kicad_mod') if lib == 'instrumento' else         os.path.join(STD, lib + '.pretty', name + '.kicad_mod')
    t = parse(open(path, encoding='utf8').read())
    out = {}
    for p in F(t, 'property'):
        if p[1] not in ('Reference', 'Value'):
            continue
        at = F(p, 'at')[0]
        lay = F(p, 'layer')[0][1]
        eff = F(p, 'effects')
        size, thick, hide = 1.0, 0.15, bool(F(p, 'hide')) and F(p, 'hide')[0][1:] != ['no']
        if eff:
            fo = F(eff[0], 'font')
            if fo:
                sz = F(fo[0], 'size'); th = F(fo[0], 'thickness')
                if sz: size = float(sz[0][1])
                if th: thick = float(th[0][1])
            if F(eff[0], 'hide'): hide = True
        out[p[1]] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0, lay, size, thick, hide)
    _MF[fpid] = out
    return out


# ------------------------------------------------------------------ placement
class Placer:
    GAP = 0.25

    def __init__(self):
        self.boxes = []  # (x0, y0, x1, y1, ref)

    def free(self, b):
        g = self.GAP
        for o in self.boxes:
            if b[0] < o[2] + g and b[2] > o[0] - g and b[1] < o[3] + g and b[3] > o[1] - g:
                return False
        return True

    def add(self, b, ref):
        self.boxes.append(tuple(b) + (ref,))


def main():
    sock, netpath = sys.argv[1], sys.argv[2]
    dry = '--dry' in sys.argv
    comps, pinnet = load_netlist(netpath)
    spos = sch_positions()
    api = Api(sock)
    doc = api.board_doc(PROJ)
    lib = Lib(api, doc)
    region = {g: r for g, _, r in GROUPS}
    grp = {r: group_of(c, pinnet, comps, spos) for r, c in comps.items()}

    plan = {}  # ref -> (x, y, rot)
    P = Placer()

    def place(ref, x, y, rot):
        d, pads, bb = lib.get(comps[ref]['fp'])
        b = bbox_rot(bb, rot)
        plan[ref] = (round(x, 3), round(y, 3), rot)
        P.add((x + b[0], y + b[1], x + b[2], y + b[3]), ref)

    # 1) main parts
    for ref, (g, dx, dy, rot) in MAIN.items():
        if ref not in comps:
            continue
        x0, y0 = region[g][:2]
        place(ref, x0 + dx, y0 + dy, rot)

    def pad_abs(ref, num):
        x, y, rot = plan[ref]
        d, pads, bb = lib.get(comps[ref]['fp'])
        out = []
        for (px, py) in pads.get(num, []):
            rx, ry = rot_pt(px, py, rot)
            out.append((x + rx, y + ry))
        return out

    # 2) passives / others: target = pad of the nearest (schematic) main part sharing a net
    mains_by_group = {}
    for r in plan:
        mains_by_group.setdefault(grp[r], []).append(r)
    rest = [r for r in comps if r not in plan]

    def target(r):
        g = grp[r]
        cand = []
        my = {p: n for (rr, p), n in pinnet.items() if rr == r}
        for m in mains_by_group.get(g, []):
            for (rr, p), n in pinnet.items():
                if rr == m and n in my.values() and n != 'GND':
                    sx = spos.get(r); sm = spos.get(m)
                    dist = math.hypot(sx[1] - sm[1], sx[2] - sm[2]) if sx and sm and sx[0] == sm[0] else 999
                    sig = 0 if n not in POWER else 1
                    cand.append((sig, dist, m, p))
        if not cand:
            return None
        cand.sort()
        return cand[0][2], cand[0][3]

    order = sorted(rest, key=lambda r: (0 if comps[r]['fp'].startswith('Capacitor') else 1, r))
    unplaced = []
    for r in order:
        t = target(r)
        g = grp[r]
        reg = region[g]
        d, pads, bb = lib.get(comps[r]['fp'])
        if t:
            m, p = t
            pa = pad_abs(m, p)
            mx, my_, _ = plan[m]
            px, py = min(pa, key=lambda q: math.hypot(q[0] - mx, q[1] - my_)) if pa else (mx, my_)
            vx, vy = px - mx, py - my_
            horiz = abs(vx) >= abs(vy)
            rot = 0 if horiz else 90
            ux, uy = (math.copysign(1, vx), 0) if horiz else (0, math.copysign(1, vy))
            sx, sy = px + ux * 1.6, py + uy * 1.6
        else:
            rot = 0
            sx, sy = (reg[0] + reg[2]) / 2, (reg[1] + reg[3]) / 2
            ux, uy = 0, 1
        b0 = bbox_rot(bb, rot)
        best = None
        step = 0.25
        for ring in range(0, 160):
            cands = []
            rr = ring * step
            if ring == 0:
                cands = [(sx, sy)]
            else:
                n = max(8, int(2 * math.pi * rr / step))
                for k in range(n):
                    a = 2 * math.pi * k / n
                    cands.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
            for (cx, cy) in cands:
                cx, cy = round(cx / 0.05) * 0.05, round(cy / 0.05) * 0.05
                b = (cx + b0[0], cy + b0[1], cx + b0[2], cy + b0[3])
                inside = b[0] >= reg[0] and b[1] >= reg[1] and b[2] <= reg[2] and b[3] <= reg[3]
                if P.free(b) and (inside or ring > 60):
                    best = (cx, cy)
                    break
            if best:
                break
        if not best:
            unplaced.append(r)
            continue
        place(r, best[0], best[1], rot)

    # 3) group outlines
    gbox = {}
    for r, (x, y, rot) in plan.items():
        b = [o for o in P.boxes if o[4] == r][0]
        g = grp[r]
        if g in gbox:
            q = gbox[g]; gbox[g] = (min(q[0], b[0]), min(q[1], b[1]), max(q[2], b[2]), max(q[3], b[3]))
        else:
            gbox[g] = b[:4]
    print('placed', len(plan), 'of', len(comps), 'unplaced', unplaced)
    for g, _, reg in GROUPS:
        print(g, [round(v, 1) for v in gbox.get(g, ())], 'region', reg, sum(1 for r in plan if grp[r] == g))
    json.dump({'plan': plan, 'group': grp, 'gbox': gbox}, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
    if dry:
        return

    # 4) create items
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
        FI, Pad, Field = M('kiapi.board.types.FootprintInstance'), M('kiapi.board.types.Pad'), M('kiapi.board.types.Field')
        FAB = enum('kiapi.board.types.BoardLayer', 'BL_F_Fab')
        for r, (x, y, rot) in plan.items():
            c = comps[r]
            d, pads, bb = lib.get(c['fp'])
            dx, dy = int(round(x * NM)), int(round(y * NM))
            inst = FI()
            inst.position.x_nm, inst.position.y_nm = dx, dy
            inst.orientation.value_degrees = 0
            inst.layer = enum('kiapi.board.types.BoardLayer', 'BL_F_Cu')
            inst.definition.CopyFrom(d)
            del inst.definition.items[:]
            for a in d.items:
                cls = M(a.type_url.split('/')[-1])
                o = cls(); a.Unpack(o)
                translate(o, dx, dy)
                if o.DESCRIPTOR.name == 'Pad':
                    n = pinnet.get((r, o.number))
                    if n:
                        o.net.name = n
                inst.definition.items.add().Pack(o)
            for fname in ('MPN', 'Manufacturer', 'LCSC'):
                v = c['fields'].get(fname) or c['props'].get(fname)
                if not v:
                    continue
                f = Field(); f.name = fname; f.visible = False
                f.text.layer = FAB
                f.text.text.text = v
                f.text.text.position.x_nm, f.text.text.position.y_nm = dx, dy
                f.text.text.attributes.size.x_nm = f.text.text.attributes.size.y_nm = NM
                f.text.text.attributes.stroke_width.value_nm = 150000
                inst.definition.items.add().Pack(f)
            for attr, src, val in (('reference_field', d.reference_field, r), ('value_field', d.value_field, c['value']),
                                   ('datasheet_field', d.datasheet_field, c['fields'].get('Datasheet', '')),
                                   ('description_field', d.description_field, c['fields'].get('Description', ''))):
                fld = getattr(inst, attr); fld.CopyFrom(src)
                fld.text.text.text = val or ''
                mf = modfields(c['fp']).get({'reference_field': 'Reference', 'value_field': 'Value'}.get(attr))
                if mf:
                    (fx, fy, fr, layer, size, thick, hide) = mf
                    fld.text.layer = enum('kiapi.board.types.BoardLayer', 'BL_' + layer.replace('.', '_'))
                    t = fld.text.text
                    t.position.x_nm, t.position.y_nm = int(round(fx * NM)), int(round(fy * NM))
                    t.attributes.size.x_nm = t.attributes.size.y_nm = int(round(size * NM))
                    t.attributes.stroke_width.value_nm = int(round(thick * NM))
                    t.attributes.angle.value_degrees = fr
                    t.attributes.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', 'HA_CENTER')
                    t.attributes.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
                    t.attributes.visible = not hide
                    fld.visible = not hide
                translate(fld, dx, dy)
            inst.attributes.CopyFrom(d.attributes)
            if 'dnp' in c['props']:
                inst.attributes.do_not_populate = True
            if 'exclude_from_bom' in c['props']:
                inst.attributes.exclude_from_bill_of_materials = True
            for u in [x for x in c['sheet_ts'].split('/') if x] + [c['ts']]:
                inst.symbol_path.path.add().value = u
            inst.symbol_path.path_human_readable = c['sheet']
            inst.symbol_sheet_name = c['props'].get('Sheetname', '')
            inst.symbol_sheet_filename = c['props'].get('Sheetfile', '')
            ci.items.add().Pack(inst)
        # group outlines and names
        S, T = M('kiapi.board.types.BoardGraphicShape'), M('kiapi.board.types.BoardText')
        names = {g: nm for g, nm, _ in GROUPS}
        for g, b in gbox.items():
            s = S(); s.layer = enum('kiapi.board.types.BoardLayer', 'BL_Dwgs_User')
            s.shape.attributes.stroke.width.value_nm = 150000
            s.shape.rectangle.top_left.x_nm = int((b[0] - 0.6) * NM); s.shape.rectangle.top_left.y_nm = int((b[1] - 0.6) * NM)
            s.shape.rectangle.bottom_right.x_nm = int((b[2] + 0.6) * NM); s.shape.rectangle.bottom_right.y_nm = int((b[3] + 0.6) * NM)
            ci.items.add().Pack(s)
            t = T(); t.layer = enum('kiapi.board.types.BoardLayer', 'BL_Cmts_User')
            t.text.text = names[g]
            t.text.position.x_nm = int((b[0] - 0.4) * NM); t.text.position.y_nm = int((b[1] - 1.2) * NM)
            t.text.attributes.size.x_nm = t.text.attributes.size.y_nm = 1000000
            t.text.attributes.stroke_width.value_nm = 150000
            t.text.attributes.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', 'HA_LEFT')
            t.text.attributes.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_BOTTOM')
            t.text.attributes.visible = True
            ci.items.add().Pack(t)
        res = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
        bad = [(i, x.status.code, x.status.error_message) for i, x in enumerate(res.created_items) if x.status.code != 1]
        print('created', len(res.created_items), 'errors', bad[:10])
        ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = 'Importar footprints del esquematico, agrupados por funcion'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
        print('commit' if ok else 'DROPPED')
    rots = {}
    for r, (x, y, rot) in plan.items():
        if rot:
            rots.setdefault(str(rot), []).append(r)
    json.dump(rots, open(os.path.join(HERE, 'rot_plan.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
