"""Shared helpers for gen_instrumento.py."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import kilib, kisch
from parts import P as PT

LIBSYMS = {}
SYM = {}


def sym(libid):
    if libid not in SYM:
        lib, name = libid.split(':')
        SYM[libid] = LIBSYMS[libid] if lib == 'instrumento' else kilib.flatten(lib, name)
    return SYM[libid]


# net colours (r, g, b)
COL = {
    'usb': (0, 132, 132), 'qspi': (132, 0, 160), 'la': (0, 90, 200), 'adc1': (0, 130, 0), 'adc2': (70, 150, 20),
    'dac': (200, 100, 0), 'clk': (200, 0, 130), 'i2c': (130, 80, 0), 'ana': (190, 0, 0), 'ctl': (90, 90, 170),
    'ref': (0, 120, 160), 'trig': (220, 60, 60), 'swd': (100, 100, 100)}

BOX = {'mcu': (60, 60, 180), 'usb': (0, 132, 132), 'pwr': (180, 40, 40), 'mem': (132, 0, 160), 'ctl': (130, 80, 0),
       'la': (0, 90, 200), 'ana': (190, 0, 0), 'adc': (0, 130, 0), 'dac': (200, 100, 0), 'note': (90, 90, 90)}

POWLIB = {'GND': 'power:GND', '+3V3': 'power:+3V3', '+5V': 'power:+5V', '+5VA': 'power:+5VA', 'VBUS': 'power:VBUS',
          '+3V3A': 'instrumento:+3V3A', 'DVDD': 'instrumento:DVDD', 'V+': 'instrumento:V+', 'VIO': 'instrumento:VIO',
          '-5VA': 'instrumento:-5VA', 'PWR_FLAG': 'power:PWR_FLAG'}

DV = {'D': (0, 1), 'U': (0, -1), 'R': (1, 0), 'L': (-1, 0)}
SIDE = {(1, 0): 'R', (-1, 0): 'L', (0, -1): 'U', (0, 1): 'D'}


class S(kisch.Sheet):
    def __init__(self, fname, title, base, paper='A3', comment=''):
        super().__init__(fname, title, paper, comment=comment)
        self.base = base
        self.cnt = {}
        self.refbase_pwr = base

    def ref(self, prefix):
        n = self.cnt.get(prefix, 0) + 1
        self.cnt[prefix] = n
        return '%s%s%02d' % (prefix, self.base, n)


def part(sh, key, libid, x, y, rot=0, unit=1, ref=None, prefix='U', value=None, dnp=False,
         refpos=None, valpos=None, mirror=False, hide_value=False):
    val, fp, mpn, man, lcsc = PT[key]
    if ref is None:
        ref = sh.ref(prefix)
    fields = {'MPN': mpn, 'Manufacturer': man, 'LCSC': lcsc} if mpn else {}
    return sh.place(libid, sym(libid), ref, value or val, x, y, rot=rot, unit=unit, fp=fp, fields=fields, dnp=dnp,
                    refpos=refpos, valpos=valpos, hide_value=hide_value, in_bom=bool(mpn), mirror=mirror)


LIB2 = {'R': 'Device:R_Small_US', 'C': 'Device:C_Small', 'L': 'Device:L_Small', 'FB': 'Device:FerriteBead_Small',
        'F': 'Device:Polyfuse_Small'}


def two(sh, key, p1, d, kind=None, side=None, dnp=False, value=None, ref=None):
    """2-pin passive with pin 1 at p1, body toward direction d (D/U/R/L). returns part."""
    kind = kind or ('FB' if key == 'FB' else 'F' if key == 'PTC' else 'L' if key.startswith('L') else key[0])
    dx, dy = DV[d]
    cx, cy = p1[0] + dx * 2.54, p1[1] + dy * 2.54
    rot = {'D': 0, 'U': 180, 'R': 90, 'L': 270}[d]
    if d in 'DU':
        side = side or 'R'
        if side == 'R':
            rp, vp = (1.5, -1.05, 'left'), (1.5, 1.05, 'left')
        else:
            rp, vp = (-1.5, -1.05, 'right'), (-1.5, 1.05, 'right')
    else:
        side = side or 'UD'
        if side == 'UD':
            rp, vp = (0, -2.2, None), (0, 2.2, None)
        elif side == 'U':
            rp, vp = (0, -4.0, None), (0, -2.2, None)
        else:
            rp, vp = (0, 2.2, None), (0, 4.0, None)
    return part(sh, key, LIB2[kind], cx, cy, rot=rot, ref=ref, prefix=kind, value=value, dnp=dnp, refpos=rp, valpos=vp)


def end(p, d, L):
    return (p[0] + d[0] * L, p[1] + d[1] * L)


def stub(sh, p, d, L=2.54, color=None):
    e = end(p, d, L)
    sh.wire(p, e, color=color)
    return kisch.P(*e)


def lab(sh, prt, pin, name, L=2.54, kind='local', shape='bidirectional', color=None):
    p = prt[pin]
    d = prt.out(pin)
    e = stub(sh, p, d, L, color)
    sh.label(name, e, SIDE[d], kind, shape)
    return e


def labat(sh, p, d, name, L=2.54, kind='local', shape='bidirectional', color=None):
    e = stub(sh, p, DV[d], L, color) if L else p
    sh.label(name, e, d, kind, shape)
    return e


def gnd(sh, pt):
    return sh.pwr('power:GND', sym('power:GND'), 'GND', pt)


def pwr(sh, name, pt):
    lib = POWLIB[name]
    return sh.pwr(lib, sym(lib), name, pt, rot=180 if name == '-5VA' else 0)


def flag(sh, pt):
    return sh.pwr('power:PWR_FLAG', sym('power:PWR_FLAG'), 'PWR_FLAG', pt)


def pin_gnd(sh, prt, pin, L=2.54):
    e = stub(sh, prt[pin], prt.out(pin), L)
    gnd(sh, e)
    return e


def pin_pwr(sh, prt, pin, name, L=2.54):
    e = stub(sh, prt[pin], prt.out(pin), L)
    pwr(sh, name, e)
    return e


def nc(sh, prt, pin):
    sh.noconn(prt[pin])


def decap(sh, key, x, y, side='R', value=None, dnp=False):
    """vertical cap: pin 1 at (x,y), GND under pin 2."""
    c = two(sh, key, (x, y), 'D', side=side, value=value, dnp=dnp)
    gnd(sh, c[2])
    return c
