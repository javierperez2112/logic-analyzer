import sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
exec(open('bisect_load.py').read().split("print('full'")[0])
from sexp import find, findall, Sym
HDR = {'version', 'generator', 'generator_version', 'uuid', 'paper', 'title_block', 'embedded_fonts', 'lib_symbols'}
base = [tree[0]] + [it for it in tree[1:] if str(it[0]) in HDR]
sym = [it for it in tree[1:] if str(it[0]) == 'symbol'][0]
def var(f, name):
    s = copy.deepcopy(sym); f(s); print(name, ok(base + [s]))
var(lambda s: s.remove(find(s, 'instances')), 'no instances')
def p(s):
    find(find(find(s, 'instances'), 'project'), 'path')[1] = '/' + str(find(tree, 'uuid')[1])
var(p, 'path=own uuid')
def nobs(s): s.remove(find(s, 'body_style'))
var(nobs, 'no body_style')
def nopos(s): s.remove(find(s, 'in_pos_files'))
var(nopos, 'no in_pos_files')
