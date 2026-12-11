"""Crea 4 agujeros de montaje M3 (NPTH 3.2 mm) H1..H4. place_holes.py <sock>"""
import sys
from kapi import Api, M, enum
NM = 1_000_000
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
POS = {'H1': (4.0, 4.0), 'H2': (96.0, 4.0), 'H3': (4.0, 86.0), 'H4': (96.0, 86.0)}
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
try:
    for ref, (x, y) in POS.items():
        p = M('kiapi.board.commands.PlaceFootprintFromLibrary')(); p.header.document.CopyFrom(doc)
        p.lib_id.library_nickname = 'MountingHole'; p.lib_id.entry_name = 'MountingHole_3.2mm_M3'
        p.position.x_nm = int(x * NM); p.position.y_nm = int(y * NM)
        p.layer = enum('kiapi.board.types.BoardLayer', 'BL_F_Cu')
        r = api.call(p, 'kiapi.common.commands.PlaceFromLibraryResponse'); print(ref, str(r)[:200].replace('\n', ' '))
    ok = True
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
    ec.message = 'Agujeros de montaje M3'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
