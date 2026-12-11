"""Symbol library helpers: load KiCad library symbols (flattening `extends`),
build project symbols, compute pin geometry."""
import os, copy, math
from sexp import parse, dump, find, findall, Sym

SYMROOT = r'C:/Users/jbplo/AppData/Local/Backplane/kicad/10.99.0-bp.13.5/share/kicad/symbols'


def _load_raw(lib, name):
    p = os.path.join(SYMROOT, lib + '.kicad_symdir', name + '.kicad_sym')
    f = parse(open(p, encoding='utf-8').read())
    return find(f, 'symbol')


def _rename_units(sym, old, new):
    for x in sym:
        if isinstance(x, list) and x and x[0] == 'symbol':
            nm = x[1]
            if nm.startswith(old + '_'):
                x[1] = new + nm[len(old):]


def flatten(lib, name):
    s = copy.deepcopy(_load_raw(lib, name))
    ext = find(s, 'extends')
    if not ext:
        return s
    parent = flatten(lib, ext[1])
    pname = parent[1]
    out = [Sym('symbol'), name]
    for x in parent[2:]:
        if isinstance(x, list) and x and x[0] == 'property':
            continue
        out.append(copy.deepcopy(x))
    # properties from the child, inserted after flags
    props = findall(s, 'property')
    # put properties before first unit symbol
    idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x and x[0] == 'symbol')
    out[idx:idx] = [copy.deepcopy(p) for p in props]
    _rename_units(out, pname, name)
    return out


def set_prop(sym, key, value, hide=None):
    for p in findall(sym, 'property'):
        if p[1] == key:
            p[2] = value
            return p
    p = [Sym('property'), key, value, [Sym('at'), 0, 0, 0],
         [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]]
    if hide is None:
        hide = True
    if hide:
        p.insert(4, [Sym('hide'), Sym('yes')])
    idx = next(i for i, x in enumerate(sym) if isinstance(x, list) and x and x[0] == 'symbol')
    sym.insert(idx, p)
    return p


def rename(sym, new):
    old = sym[1]
    sym[1] = new
    _rename_units(sym, old, new)
    return sym


def pins(sym):
    """[(unit, number, name, type, x, y, angle)] in library coordinates (y up)."""
    out = []
    for u in findall(sym, 'symbol'):
        parts = u[1].rsplit('_', 2)
        unit = int(parts[-2])
        for p in findall(u, 'pin'):
            at = find(p, 'at')
            out.append((unit, str(find(p, 'number')[1]), str(find(p, 'name')[1]), str(p[1]),
                        float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0))
    return out


def bbox(sym, unit):
    xs, ys = [], []
    for u in findall(sym, 'symbol'):
        parts = u[1].rsplit('_', 2)
        un = int(parts[-2])
        if un not in (0, unit):
            continue
        for g in u:
            if not isinstance(g, list):
                continue
            if g[0] == 'rectangle':
                s, e = find(g, 'start'), find(g, 'end')
                xs += [float(s[1]), float(e[1])]
                ys += [float(s[2]), float(e[2])]
            elif g[0] in ('polyline', 'bezier'):
                for xy in findall(find(g, 'pts'), 'xy'):
                    xs.append(float(xy[1])); ys.append(float(xy[2]))
            elif g[0] == 'circle':
                c = find(g, 'center'); r = float(find(g, 'radius')[1])
                xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]
            elif g[0] == 'pin':
                at = find(g, 'at')
                xs.append(float(at[1])); ys.append(float(at[2]))
    if not xs:
        return (-1, -1, 1, 1)
    return (min(xs), min(ys), max(xs), max(ys))


# ---------------------------------------------------------------- builders
def _font(sz=1.27):
    return [Sym('effects'), [Sym('font'), [Sym('size'), sz, sz]]]


def _prop(k, v, x=0, y=0, hide=False, justify=None):
    p = [Sym('property'), k, v, [Sym('at'), x, y, 0]]
    if hide:
        p.append([Sym('hide'), Sym('yes')])
    e = _font()
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    p.append(e)
    return p


def _pin(typ, x, y, ang, length, name, num, hide_name=False):
    return [Sym('pin'), Sym(typ), Sym('line'), [Sym('at'), x, y, ang], [Sym('length'), length],
            [Sym('name'), name, _font()], [Sym('number'), str(num), _font()]]


def make_ic(name, ref, value, fp, desc, box, pinspec, datasheet='', pin_len=2.54):
    """box = (x0, y0, x1, y1) lib coords (y up).
    pinspec: list of (num, name, type, side, pos) side in L/R/T/B, pos = y for L/R, x for T/B."""
    x0, y0, x1, y1 = box
    s = [Sym('symbol'), name,
         [Sym('pin_names'), [Sym('offset'), 0.762]],
         [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
         _prop('Reference', ref, x0, y1 + 1.27, justify='left bottom'),
         _prop('Value', value, x0, y0 - 1.27, justify='left top'),
         _prop('Footprint', fp, 0, 0, hide=True),
         _prop('Datasheet', datasheet, 0, 0, hide=True),
         _prop('Description', desc, 0, 0, hide=True)]
    g = [Sym('symbol'), name + '_0_1',
         [Sym('rectangle'), [Sym('start'), x0, y1], [Sym('end'), x1, y0],
          [Sym('stroke'), [Sym('width'), 0.254], [Sym('type'), Sym('default')]],
          [Sym('fill'), [Sym('type'), Sym('background')]]]]
    u = [Sym('symbol'), name + '_1_1']
    for num, pname, typ, side, pos in pinspec:
        if side == 'L':
            u.append(_pin(typ, x0 - pin_len, pos, 0, pin_len, pname, num))
        elif side == 'R':
            u.append(_pin(typ, x1 + pin_len, pos, 180, pin_len, pname, num))
        elif side == 'T':
            u.append(_pin(typ, pos, y1 + pin_len, 270, pin_len, pname, num))
        elif side == 'B':
            u.append(_pin(typ, pos, y0 - pin_len, 90, pin_len, pname, num))
    s += [g, u, [Sym('embedded_fonts'), Sym('no')]]
    return s


def make_power(name, template='VDD'):
    s = flatten('power', template)
    rename(s, name)
    set_prop(s, 'Value', name)
    set_prop(s, 'Description', 'Power symbol creates a global label with name "%s"' % name)
    for u in findall(s, 'symbol'):
        for p in findall(u, 'pin'):
            find(p, 'name')[1] = name
    return s


def write_lib(path, syms):
    lib = [Sym('kicad_symbol_lib'), [Sym('version'), 20251024], [Sym('generator'), 'kicad_symbol_editor'],
           [Sym('generator_version'), '10.0']] + syms
    open(path, 'w', encoding='utf-8', newline='\n').write(dump(lib) + '\n')
