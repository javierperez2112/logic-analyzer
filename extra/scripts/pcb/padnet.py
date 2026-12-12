"""Asigna redes a pads: padnet.py <sock> 'Y301.1=+3V3' 'Y301.3=Net-(Y301-OUT)' ...  (red vacia '' = sin red)"""
import sys
from kapi import Api, M, enum
from fpmove import get_fps, apply
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc); Pad = M('kiapi.board.types.Pad')
nets = {}
for f in fps.values():
    for it in f.definition.items:
        if it.type_url.endswith('.Pad'):
            p = Pad(); it.Unpack(p)
            if p.net.name: nets.setdefault(p.net.name, p.net)
want = {}
for a in sys.argv[2:]:
    k, v = a.split('=', 1); r, n = k.split('.'); want.setdefault(r, {})[n] = v
touched = []
for r, pm in want.items():
    f = fps[r]; items = list(f.definition.items); f.definition.ClearField('items')
    for it in items:
        if it.type_url.endswith('.Pad'):
            p = Pad(); it.Unpack(p)
            if p.number in pm:
                nm = pm[p.number]
                p.ClearField('net')
                if nm:
                    if nm in nets: p.net.CopyFrom(nets[nm])
                    else: p.net.name = nm
                it2 = f.definition.items.add(); it2.Pack(p); continue
        f.definition.items.add().CopyFrom(it)
    touched.append(r)
apply(api, doc, fps, touched, 'Redes del oscilador')
