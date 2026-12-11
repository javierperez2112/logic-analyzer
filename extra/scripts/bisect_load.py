"""Find which top-level item kinds make kicad-cli fail to load a schematic."""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump

src = sys.argv[1]
tmp = os.path.join(os.environ.get('TEMP', '.'), 'inst_out', 'bis')
os.makedirs(tmp, exist_ok=True)
tree = parse(open(src, encoding='utf-8').read())


def ok(t):
    f = os.path.join(tmp, 'x.kicad_sch')
    open(f, 'w', encoding='utf-8', newline='\n').write(dump(t) + '\n')
    r = subprocess.run([os.environ.get('BACKPLANE_KICAD_CLI', 'kicad-cli'), 'sch', 'export', 'netlist', '-o', os.path.join(tmp, 'x.net'), f],
                       capture_output=True, text=True)
    return 'Failed' not in (r.stdout + r.stderr)


print('full', ok(tree))
kinds = sorted(set(str(it[0]) for it in tree[1:] if isinstance(it, list)))
for k in kinds:
    t = [tree[0]] + [it for it in tree[1:] if not (isinstance(it, list) and str(it[0]) == k)]
    print('without', k, ok(t))
HDR = {'version', 'generator', 'generator_version', 'uuid', 'paper', 'title_block', 'embedded_fonts'}
print('header only', ok([tree[0]] + [it for it in tree[1:] if str(it[0]) in HDR]))
for k in kinds:
    if k in HDR:
        continue
    t = [tree[0]] + [it for it in tree[1:] if str(it[0]) in HDR or str(it[0]) == k or (k == 'symbol' and str(it[0]) == 'lib_symbols')]
    print('only', k, ok(t))
