"""Minimal S-expression reader/writer for KiCad files."""
import re
BS = chr(92)

class Sym(str):
    """Bare atom (unquoted)."""
    pass

_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)

def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == '':
                break
            raise ValueError('parse error at %d' % pos)
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            e = stack.pop()
            stack[-1].append(e)
        elif m.group(3) is not None:
            stack[-1].append(m.group(3).replace(BS+'"', '"').replace(BS+'n', chr(10)).replace(BS+BS, BS))
        else:
            stack[-1].append(Sym(m.group(4)))
    return stack[0][0]

def q(s):
    return '"' + str(s).replace(BS, BS+BS).replace('"', BS+'"').replace(chr(10), BS+'n') + '"'

def fmtnum(v):
    if isinstance(v, float):
        s = ('%.4f' % v).rstrip('0').rstrip('.')
        if s == '-0':
            s = '0'
        return s
    return str(v)

def dump(e, ind=0):
    if isinstance(e, list):
        if not e:
            return '()'
        simple = all(not isinstance(x, list) for x in e)
        if simple and len(e) <= 8:
            return '(' + ' '.join(dump(x) for x in e) + ')'
        head = []
        rest = []
        i = 0
        while i < len(e) and not isinstance(e[i], list):
            head.append(dump(e[i]))
            i += 1
        out = '(' + ' '.join(head)
        for x in e[i:]:
            out += '\n' + '\t' * (ind + 1) + dump(x, ind + 1)
        out += '\n' + '\t' * ind + ')'
        return out
    if isinstance(e, Sym):
        return str(e)
    if isinstance(e, (int, float)):
        return fmtnum(e)
    return q(e)

def find(e, key):
    for x in e:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None

def findall(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
