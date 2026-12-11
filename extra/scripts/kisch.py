"""Geometry-level KiCad schematic writer used by gen_instrumento.py.

Coordinates in mm, schematic frame (y down). Everything snaps to 1.27 mm.
"""
import math, uuid, copy
from sexp import Sym, dump, find, findall
import kilib

PROJECT = 'instrumento'
NS = uuid.UUID('6b1d3f0e-2a6c-4d8e-9a51-7c0de0a1b2c3')
G = 1.27


def U(*key):
    return str(uuid.uuid5(NS, '/'.join(str(k) for k in key)))


def snap(v):
    return round(round(v / G) * G, 4)


def P(x, y):
    return (snap(x), snap(y))


def font(sz=1.27, bold=False, color=None, italic=False):
    f = [Sym('font'), [Sym('size'), sz, sz]]
    if bold:
        f.append([Sym('thickness'), round(sz * 0.2, 3)])
        f.append([Sym('bold'), Sym('yes')])
    if italic:
        f.append([Sym('italic'), Sym('yes')])
    if color:
        f.append([Sym('color')] + list(color) + [1])
    return f


def effects(sz=1.27, justify=None, hide=False, bold=False, color=None):
    e = [Sym('effects'), font(sz, bold, color)]
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    if hide:
        e.append([Sym('hide'), Sym('yes')])
    return e


def rot_pt(px, py, rot):
    """library point (y up) -> offset in schematic frame for symbol rotation rot (deg)."""
    x, y = px, -py
    t = math.radians(rot)
    c, s = round(math.cos(t)), round(math.sin(t))
    return (x * c + y * s, -x * s + y * c)


DIRS = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}  # screen vectors for lib angles (y down)


class Part:
    def __init__(self, sheet, libid, sym, ref, unit, x, y, rot, mirror=False):
        self.sheet, self.libid, self.sym, self.ref, self.unit = sheet, libid, sym, ref, unit
        self.x, self.y, self.rot = x, y, rot
        self.pinmap = {}
        for (u, num, name, typ, px, py, ang) in kilib.pins(sym):
            if u not in (0, unit):
                continue
            dx, dy = rot_pt(px, py, rot)
            if mirror == 'x':
                dy = -dy
            elif mirror:
                dx = -dx
            # outward direction: opposite of pin direction (toward body)
            bx, by = rot_pt(math.cos(math.radians(ang)), math.sin(math.radians(ang)), rot)
            if mirror == 'x':
                by = -by
            elif mirror:
                bx = -bx
            self.pinmap.setdefault(num, (P(x + dx, y + dy), (-round(bx), -round(by)), name, typ))

    def __getitem__(self, num):
        return self.pinmap[str(num)][0]

    def out(self, num):
        return self.pinmap[str(num)][1]

    def by_name(self, name):
        return [n for n, v in self.pinmap.items() if v[2] == name]


class Sheet:
    def __init__(self, fname, title, paper='A3', page='1', comment=''):
        self.fname, self.title, self.paper = fname, title, paper
        self.uuid = U(fname, 'sheet')
        self.items = []
        self.libsyms = {}
        self.parts = []
        self.wires = []      # [(p1, p2, color)]
        self.labels = []     # (pt)
        self.npwr = 0
        self.comment = comment
        self.instances = None  # list of (path, refmap func)
        self.sheets = []
        self.nc_points = []

    # ---------------------------------------------------------- symbols
    def libsym(self, libid, sym):
        if libid not in self.libsyms:
            s = copy.deepcopy(sym)
            s[1] = libid
            self.libsyms[libid] = s
        return self.libsyms[libid]

    def place(self, libid, sym, ref, value, x, y, rot=0, unit=1, fp='', fields=None,
              dnp=False, refpos=None, valpos=None, hide_value=False, in_bom=True, on_board=True,
              datasheet='', desc='', mirror=False):
        x, y = snap(x), snap(y)
        self.libsym(libid, sym)
        part = Part(self, libid, sym, ref, unit, x, y, rot, mirror)
        props = []
        isPower = ref.startswith('#')
        # default text positions
        if refpos is None or valpos is None:
            bx0, by0, bx1, by1 = kilib.bbox(sym, unit)
            corners = [rot_pt(bx0, by0, rot), rot_pt(bx1, by1, rot)]
            sx0 = min(c[0] for c in corners); sx1 = max(c[0] for c in corners)
            sy0 = min(c[1] for c in corners); sy1 = max(c[1] for c in corners)
            if refpos is None:
                refpos = (sx1 + 0.5, sy0 + 0.5 * (sy1 - sy0) - 1.0, 'left')
            if valpos is None:
                valpos = (sx1 + 0.5, sy0 + 0.5 * (sy1 - sy0) + 1.0, 'left')
        def pr(k, v, pos, hide=False):
            if pos is None:
                pos = (0, 0, None)
            j = pos[2] if len(pos) > 2 else None
            base = (rot + (180 if mirror == 'x' else 0)) % 360
            if j and ((base in (90, 180)) != bool(mirror)):
                j = ' '.join({'left': 'right', 'right': 'left'}.get(t, t) for t in j.split())
            p = [Sym('property'), k, v, [Sym('at'), snap4(x + pos[0]), snap4(y + pos[1]), 90 if rot in (90, 270) else 0]]
            if hide:
                p.append([Sym('hide'), Sym('yes')])
            p += [[Sym('show_name'), Sym('no')], [Sym('do_not_autoplace'), Sym('yes')]]
            p.append(effects(1.27, j, False))
            return p
        props.append(pr('Reference', ref, refpos, hide=isPower))
        props.append(pr('Value', value, valpos, hide=hide_value))
        props.append(pr('Footprint', fp, (0, 0), hide=True))
        props.append(pr('Datasheet', datasheet, (0, 0), hide=True))
        props.append(pr('Description', desc, (0, 0), hide=True))
        for k, v in (fields or {}).items():
            props.append(pr(k, v, (0, 0), hide=True))
        e = [Sym('symbol'), [Sym('lib_id'), libid], [Sym('at'), x, y, rot]] + ([[Sym('mirror'), Sym('x' if mirror == 'x' else 'y')]] if mirror else []) + [[Sym('unit'), unit],
             [Sym('body_style'), 1],
             [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes' if in_bom else 'no')],
             [Sym('on_board'), Sym('yes' if on_board else 'no')], [Sym('in_pos_files'), Sym('yes' if on_board else 'no')],
             [Sym('dnp'), Sym('yes' if dnp else 'no')],
             [Sym('uuid'), U(self.fname, 'sym', ref, unit)]] + props
        for num in sorted(set(p[1] for p in kilib.pins(sym) if p[0] in (0, unit))):
            e.append([Sym('pin'), num, [Sym('uuid'), U(self.fname, 'pin', ref, unit, num)]])
        e.append(('INSTANCES', ref, unit))
        self.items.append(e)
        self.parts.append(part)
        return part

    # ---------------------------------------------------------- primitives
    def wire(self, *pts, color=None):
        pts = [P(*p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            if a[0] != b[0] and a[1] != b[1]:
                # L route: horizontal first
                m = (b[0], a[1])
                self.wires.append((a, m, color)); self.wires.append((m, b, color))
            else:
                self.wires.append((a, b, color))

    def wire_v(self, a, b, color=None):
        """L route vertical first."""
        a, b = P(*a), P(*b)
        if a[0] != b[0] and a[1] != b[1]:
            m = (a[0], b[1])
            self.wire(a, m, color=color); self.wire(m, b, color=color)
        else:
            self.wire(a, b, color=color)

    def label(self, text, pt, side='R', kind='local', shape='bidirectional', sz=1.27):
        x, y = P(*pt)
        ang = {'R': 0, 'U': 90, 'L': 180, 'D': 270}[side]
        if kind == 'local':
            j = {'R': 'left bottom', 'U': 'left bottom', 'L': 'right bottom', 'D': 'right bottom'}[side]
            e = [Sym('label'), text, [Sym('at'), x, y, ang], effects(sz, j), [Sym('uuid'), U(self.fname, 'lbl', text, x, y)]]
        elif kind == 'global':
            j = {'R': 'left', 'U': 'left', 'L': 'right', 'D': 'right'}[side]
            e = [Sym('global_label'), text, [Sym('shape'), Sym(shape)], [Sym('at'), x, y, ang],
                 [Sym('fields_autoplaced'), Sym('yes')], effects(sz, j), [Sym('uuid'), U(self.fname, 'glb', text, x, y)],
                 [Sym('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [Sym('at'), x, y, 0],
                  [Sym('hide'), Sym('yes')], [Sym('show_name'), Sym('no')], [Sym('do_not_autoplace'), Sym('no')], effects(1.27, j)]]
        else:
            j = {'R': 'left', 'U': 'left', 'L': 'right', 'D': 'right'}[side]
            e = [Sym('hierarchical_label'), text, [Sym('shape'), Sym(shape)], [Sym('at'), x, y, ang], effects(sz, j),
                 [Sym('uuid'), U(self.fname, 'hlb', text, x, y)]]
        self.items.append(e)
        self.labels.append((x, y))

    def noconn(self, pt):
        x, y = P(*pt)
        self.items.append([Sym('no_connect'), [Sym('at'), x, y], [Sym('uuid'), U(self.fname, 'nc', x, y)]])
        self.nc_points.append((x, y))

    def rect(self, x0, y0, x1, y1, color, title=None, tsize=2.0):
        self.items.append([Sym('rectangle'), [Sym('start'), snap4(x0), snap4(y0)], [Sym('end'), snap4(x1), snap4(y1)],
                           [Sym('stroke'), [Sym('width'), 0.3], [Sym('type'), Sym('dash')], [Sym('color')] + list(color) + [1]],
                           [Sym('fill'), [Sym('type'), Sym('color')], [Sym('color')] + list(color) + [0.06]],
                           [Sym('uuid'), U(self.fname, 'rect', x0, y0)]])
        if title:
            self.text(title, x0 + 1.5, y0 + 1.5, sz=tsize, bold=True, color=color)

    def text(self, s, x, y, sz=1.27, bold=False, color=None, justify='left top'):
        self.items.append([Sym('text'), s, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), snap4(x), snap4(y), 0],
                           effects(sz, justify, bold=bold, color=color), [Sym('uuid'), U(self.fname, 'txt', s[:40], x, y)]])

    # ---------------------------------------------------------- helpers
    def pwr(self, sym_libid, sym, name, pt, rot=0):
        self.npwr += 1
        ref = '#PWR%s%03d' % (self.refbase_pwr, self.npwr)
        x, y = P(*pt)
        if rot == 0 and name in ('GND',):
            vp = (0, 3.81, None)
        elif rot == 180:
            vp = (0, 4.2, None)
        else:
            vp = (0, -3.6, None)
        if name == 'PWR_FLAG':
            ref = '#FLG%s%03d' % (self.refbase_pwr, self.npwr)
            vp = (0, -3.6, None)
        return self.place(sym_libid, sym, ref, name, x, y, rot=rot, refpos=(0, 0, None), valpos=vp)

    def finalize(self):
        """split wires at T points, add junctions, sanity checks."""
        changed = True
        wires = [(a, b, c) for a, b, c in self.wires]
        def on_interior(p, a, b):
            if a[0] == b[0] == p[0]:
                return min(a[1], b[1]) < p[1] < max(a[1], b[1])
            if a[1] == b[1] == p[1]:
                return min(a[0], b[0]) < p[0] < max(a[0], b[0])
            return False
        pinpts = []
        for part in self.parts:
            for num, (pt, d, nm, typ) in part.pinmap.items():
                pinpts.append((pt, part.ref, num))
        ends = set()
        for a, b, c in wires:
            ends.add(a); ends.add(b)
        # points that may split wires: wire ends, pin points, label points
        cand = set(ends) | set(p for p, r, n in pinpts) | set(self.labels)
        out = []
        for a, b, c in wires:
            cuts = [p for p in cand if on_interior(p, a, b)]
            if not cuts:
                out.append((a, b, c)); continue
            pts = sorted([a, b] + cuts, key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
            for u, v in zip(pts, pts[1:]):
                out.append((u, v, c))
        # dedupe
        seen = set(); w2 = []
        for a, b, c in out:
            k = (min(a, b), max(a, b))
            if k in seen:
                continue
            seen.add(k); w2.append((a, b, c))
        self.wires = w2
        cnt = {}
        for a, b, c in w2:
            cnt[a] = cnt.get(a, 0) + 1; cnt[b] = cnt.get(b, 0) + 1
        for p, r, n in pinpts:
            if p in cnt:
                cnt[p] += 1
        self.junctions = sorted(p for p, n in cnt.items() if n >= 3)
        # check pins coincide (two pins at same point w/o wire is fine but report)
        pp = {}
        for p, r, n in pinpts:
            pp.setdefault(p, []).append((r, n))
        self.warn = []
        for p, l in pp.items():
            if len(l) > 1 and len(set(r for r, n in l)) > 1:
                self.warn.append('pins overlap at %s: %s' % (p, l))

    def to_sexp(self, instances, root_uuid, title_extra=None, is_root=False, date='2026-12-11'):
        """instances: list of (path, refmap) where refmap(ref)->ref."""
        self.finalize()
        out = [Sym('kicad_sch'), [Sym('version'), 20261025], [Sym('generator'), 'eeschema'],
               [Sym('generator_version'), '10.99'], [Sym('uuid'), self.uuid if not is_root else root_uuid],
               [Sym('paper'), self.paper],
               [Sym('title_block'), [Sym('title'), self.title], [Sym('date'), date], [Sym('rev'), 'A'],
                [Sym('company'), 'instrumento USB'],
                [Sym('comment'), 1, self.comment]]]
        out.append([Sym('lib_symbols')] + list(self.libsyms.values()))
        for j in self.junctions:
            out.append([Sym('junction'), [Sym('at'), j[0], j[1]], [Sym('diameter'), 0], [Sym('color'), 0, 0, 0, 0],
                        [Sym('uuid'), U(self.fname, 'j', j)]])
        for a, b, c in self.wires:
            st = [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]]
            if c:
                st.append([Sym('color')] + list(c) + [1])
            out.append([Sym('wire'), [Sym('pts'), [Sym('xy'), a[0], a[1]], [Sym('xy'), b[0], b[1]]], st,
                        [Sym('uuid'), U(self.fname, 'w', a, b)]])
        for it in self.items:
            if it and it[0] == 'symbol' and isinstance(it[-1], tuple):
                _, ref, unit = it[-1]
                e = it[:-1]
                inst = [Sym('instances')]
                proj = [Sym('project'), PROJECT]
                for path, refmap in instances:
                    proj.append([Sym('path'), path, [Sym('reference'), refmap(ref)], [Sym('unit'), unit]])
                inst.append(proj)
                e = e + [inst]
                # reference property text for the first instance
                for p in e:
                    if isinstance(p, list) and p and p[0] == 'property' and p[1] == 'Reference':
                        p[2] = instances[0][1](ref)
                out.append(e)
            else:
                out.append(it)
        for sh in self.sheets:
            out.append(sh)
        if is_root:
            out.append([Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]])
        out.append([Sym('embedded_fonts'), Sym('no')])
        return out


def snap4(v):
    return round(v, 4)
