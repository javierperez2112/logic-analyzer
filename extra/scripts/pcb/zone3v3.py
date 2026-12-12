"""zone3v3.py <sock> save|delete|restore : guarda (zone3v3.bin), borra o restaura la zona 3V3_In2 (para rutear rieles sobre In2)."""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
cmd = sys.argv[2]
BIN = 'zone3v3.bin'
def zones():
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_ZONE'))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items
Z = M('kiapi.board.types.Zone')
def commit(fn, msg):
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
    try:
        fn(); ok = True
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = msg
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
if cmd in ('save', 'delete'):
    for a in zones():
        z = Z(); a.Unpack(z)
        if z.name == '3V3_In2':
            if cmd == 'save':
                open(BIN, 'wb').write(a.SerializeToString()); print('guardada', len(a.SerializeToString()))
            else:
                d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc); d.item_ids.add().CopyFrom(z.id)
                commit(lambda: api.call(d, 'kiapi.common.commands.DeleteItemsResponse'), 'quitar 3V3_In2 (temporal)')
                print('borrada')
else:
    from google.protobuf import any_pb2
    raw = open(BIN, 'rb').read()
    c = M('kiapi.common.commands.CreateItems')(); c.header.document.CopyFrom(doc); c.items.add().ParseFromString(raw)
    commit(lambda: print(api.call(c, 'kiapi.common.commands.CreateItemsResponse').created_items[0].status), 'restaurar 3V3_In2')
