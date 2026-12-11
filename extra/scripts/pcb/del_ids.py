"""Delete items by KIID in one commit. Usage: del_ids.py <sock> <ids.json> [n]"""
import sys, json
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
ids = json.load(open(sys.argv[2]))
if len(sys.argv) > 3:
    ids = ids[:int(sys.argv[3])]
d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
for i in ids:
    d.item_ids.add().value = i
bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
ok = False
try:
    r = api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    st = __import__('collections').Counter(x.status for x in r.deleted_items)
    print('deleted', len(r.deleted_items), dict(st)); ok = True
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
    ec.message = 'Borrar copias de campos'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
