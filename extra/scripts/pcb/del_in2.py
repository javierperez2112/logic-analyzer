"""del_in2.py <sock> RED [RED...]: borra las pistas de In2.Cu de esas redes"""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento'); nets = set(sys.argv[2:])
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_TRACE'))
IN2 = enum('kiapi.board.types.BoardLayer', 'BL_In2_Cu'); ids = []
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = M('kiapi.board.types.Track')(); a.Unpack(t)
    if t.layer == IN2 and t.net.name in nets: ids.append(t.id)
print(len(ids), 'a borrar')
if ids:
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in ids: d.item_ids.add().CopyFrom(i)
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'borrar In2'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
