import sys, os
sys.path.insert(0, os.path.dirname(__file__))
exec(open('bisect_load.py').read().split("print('full'")[0])
HDR = {'version', 'generator', 'generator_version', 'uuid', 'paper', 'title_block', 'embedded_fonts', 'lib_symbols'}
base = [tree[0]] + [it for it in tree[1:] if str(it[0]) in HDR]
for k in ('text', 'symbol'):
    items = [it for it in tree[1:] if str(it[0]) == k]
    bad = [it for it in items if not ok(base + [it])]
    print(k, len(items), 'bad', len(bad))
    for it in bad[:3]:
        print(dump(it)[:1500])
