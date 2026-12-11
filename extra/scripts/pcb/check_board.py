"""Verifica la placa guardada contra el netlist: footprints, redes por pad, campos, DNP, MPN repetidos."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from sexp import parse
def F(n, k): return [c for c in n if isinstance(c, list) and c and c[0] == k]
net = parse(open(sys.argv[2], encoding='utf8').read())
comps = {}
for c in F(F(net, 'components')[0], 'comp'):
    props = {F(p, 'name')[0][1]: (F(p, 'value')[0][1] if F(p, 'value') else '') for p in F(c, 'property')}
    comps[F(c, 'ref')[0][1]] = (F(c, 'value')[0][1], F(c, 'footprint')[0][1], props)
pinnet = {}
for n in F(F(net, 'nets')[0], 'net'):
    for x in F(n, 'node'):
        pinnet[(F(x, 'ref')[0][1], F(x, 'pin')[0][1])] = F(n, 'name')[0][1]
b = parse(open(sys.argv[1], encoding='utf8').read())
err = []; seen = set(); n_fp = 0; small = []
for fp in F(b, 'footprint'):
    n_fp += 1
    lib = fp[1]
    pr = {}
    names = []
    for p in F(fp, 'property'):
        names.append(p[1]); pr[p[1]] = p[2]
    ref = pr.get('Reference')
    seen.add(ref)
    dup = [x for x in set(names) if names.count(x) > 1]
    if dup: err.append('%s campos repetidos %s' % (ref, dup))
    if ref not in comps: err.append('%s no esta en el netlist' % ref); continue
    val, fpn, props = comps[ref]
    if lib != fpn: err.append('%s footprint %s != %s' % (ref, lib, fpn))
    if pr.get('Value') != val: err.append('%s valor %s != %s' % (ref, pr.get('Value'), val))
    for k in ('MPN', 'Manufacturer', 'LCSC'):
        if props.get(k) and pr.get(k) != props.get(k): err.append('%s %s %r != %r' % (ref, k, pr.get(k), props.get(k)))
    attr = F(fp, 'attr')
    a = attr[0] if attr else []
    if ('dnp' in props) != ('dnp' in a): err.append('%s DNP no coincide' % ref)
    if ('exclude_from_bom' in props) != ('exclude_from_bom' in a): err.append('%s exclude_from_bom no coincide' % ref)
    if '0402' in lib or '1005Metric' in lib: small.append(ref)
    for pad in F(fp, 'pad'):
        num = pad[1]
        nn = F(pad, 'net')
        got = nn[0][-1] if nn else ''
        want = pinnet.get((ref, num), '')
        if num and want != got and not (want.startswith('unconnected-') and got in ('', want)):
            err.append('%s.%s red %r != %r' % (ref, num, got, want))
    if not F(fp, 'path'): err.append('%s sin path de simbolo' % ref)
    mods = F(fp, 'model')
    if not mods and not lib.startswith('TestPoint'): err.append('%s sin modelo 3D' % ref)
missing = set(comps) - seen
print('footprints', n_fp, 'netlist', len(comps), 'faltan', sorted(missing))
print('0402:', small)
print('errores', len(err)); print('\n'.join(err[:40]))
