"""Campos y enlace al simbolo del oscilador; crea C324/C325 clonando C322/C604. fpfix.py <sock>"""
import sys
from kapi import Api, M, enum
from fpmove import get_fps, apply
NM = 1e6
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc); Field = M('kiapi.board.types.Field')
SYM = {'Y301': 'ea26b69a-999c-41e8-b0b1-31531fc8e9e2', 'R312': '844bbf54-8048-4c01-940b-65c2dcf4657a',
       'C324': 'c635ca4b-d931-4b80-b011-2c019840ad41', 'C325': '09ea66a9-9957-4bc7-a061-8e895f584f0c'}
FIELDS = {'Y301': ('12MHz', {'MPN': 'OT7EL89CJI-111YLC-12M', 'Manufacturer': 'YXC Crystal Oscillators', 'LCSC': 'C7425461'}),
          'R312': ('33R', {'MPN': '0603WAF330JT5E', 'Manufacturer': 'UNI-ROYAL(Uniroyal Elec)', 'LCSC': 'C23140'}),
          'C324': ('100nF', {'MPN': 'CC0603KRX7R9BB104', 'Manufacturer': 'YAGEO', 'LCSC': 'C14663'}),
          'C325': ('1uF', {'MPN': 'CL10A105KB8NNNC', 'Manufacturer': 'Samsung Electro-Mechanics', 'LCSC': 'C15849'})}
POS = {'C324': (72.0, 53.0), 'C325': (74.0, 53.0)}
CLONE = {'C324': 'C322', 'C325': 'C604'}


def setf(f, ref):
    val, fl = FIELDS[ref]
    f.value_field.text.text.text = val
    items = list(f.definition.items); f.definition.ClearField('items')
    for it in items:
        if it.type_url.endswith('.Field'):
            x = Field(); it.Unpack(x)
            if x.name in fl: x.text.text.text = fl[x.name]
            if x.name == 'Value': x.text.text.text = val
            if x.name == 'Reference': x.text.text.text = ref
            f.definition.items.add().Pack(x)
        else:
            f.definition.items.add().CopyFrom(it)
    f.reference_field.text.text.text = ref
    f.symbol_path.path[-1].value = SYM[ref]


upd = []
for ref in ('Y301', 'R312'):
    setf(fps[ref], ref); upd.append(ref)
apply(api, doc, fps, upd, 'Campos del oscilador y enlace al esquematico')

new = M('kiapi.common.commands.CreateItems')(); new.header.document.CopyFrom(doc)
FI = M('kiapi.board.types.FootprintInstance')
for ref in ('C324', 'C325'):
    if ref in fps: continue
    f = FI(); f.CopyFrom(fps[CLONE[ref]]); f.ClearField('id')
    f.position.x_nm = int(POS[ref][0] * NM); f.position.y_nm = int(POS[ref][1] * NM)
    setf(f, ref); new.items.add().Pack(f)
if new.items:
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
    try:
        res = api.call(new, 'kiapi.common.commands.CreateItemsResponse')
        print([x.status.code for x in res.created_items], [x.status.error_message for x in res.created_items][:2]); ok = all(x.status.code == 1 for x in res.created_items)
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'C324/C325 del oscilador'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
