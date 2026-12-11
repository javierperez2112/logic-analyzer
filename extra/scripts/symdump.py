import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, findall
SYMROOT = r'C:/Users/jbplo/AppData/Local/Backplane/kicad/10.99.0-bp.13.5/share/kicad/symbols'
def load(libid):
    lib, name = libid.split(':')
    p = os.path.join(SYMROOT, lib + '.kicad_symdir', name + '.kicad_sym')
    return parse(open(p, encoding='utf-8').read())
def pins(s):
    out = []
    def walk(e, unit):
        for x in e:
            if isinstance(x, list) and x:
                if x[0] == 'symbol':
                    nm = x[1]; parts = nm.rsplit('_', 2)
                    u = int(parts[-2]) if len(parts) >= 3 and parts[-2].isdigit() else unit
                    walk(x, u)
                elif x[0] == 'pin':
                    at = find(x, 'at'); nm = find(x, 'name')[1]; num = find(x, 'number')[1]
                    out.append((unit, num, nm, x[1], float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0, float(find(x, 'length')[1])))
    walk(s, 0)
    return out
if __name__ == '__main__':
    for libid in sys.argv[1:]:
        f = load(libid)
        s = find(f, 'symbol')
        ext = find(s, 'extends')
        print('==', libid, 'extends', ext[1] if ext else None)
        for p in find(s, 'property') and findall(s, 'property'):
            if p[1] in ('Footprint', 'Reference', 'Value'):
                print('  ', p[1], p[2])
        for p in sorted(pins(s), key=lambda p: (p[0], int(p[1]) if p[1].isdigit() else 999, p[1])):
            print('   u%d %4s %-14s %-12s (%g,%g) %d L%g' % p)
