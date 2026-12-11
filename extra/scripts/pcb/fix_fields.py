"""Move footprint fields that stayed behind when their footprint was moved as a group.

A field whose distance to its footprint is more than LIM mm is shifted by the group's move (groups_ops.json).
Usage: fix_fields.py <sock> [--dry]
"""
import sys, os, json
from kapi import Api, M, enum

HERE = os.path.dirname(os.path.abspath(__file__))
NM = 1_000_000
LIM = 15.0


def main():
    sock = sys.argv[1]; dry = '--dry' in sys.argv
    api = Api(sock)
    doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
    delta = {}
    for op in json.load(open(os.path.join(HERE, 'groups_ops.json'))):
        for r in op['move']:
            delta[r] = op['by']
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
    r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
    FI, Field = M('kiapi.board.types.FootprintInstance'), M('kiapi.board.types.Field')
    upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
    nfp = nf = 0
    for a in r.items:
        f = FI(); a.Unpack(f)
        ref = f.reference_field.text.text.text
        dx, dy = (int(round(v * NM)) for v in delta[ref])
        px, py = f.position.x_nm, f.position.y_nm
        changed = False

        def fix(pos):
            nonlocal changed, nf
            if abs(pos.x_nm - px) > LIM * NM or abs(pos.y_nm - py) > LIM * NM:
                pos.x_nm += dx; pos.y_nm += dy; changed = True; nf += 1

        for fld in (f.reference_field, f.value_field, f.datasheet_field, f.description_field):
            fix(fld.text.text.position)
        for it in f.definition.items:
            if it.type_url.endswith('.Field'):
                o = Field(); it.Unpack(o)
                c0 = changed
                fix(o.text.text.position)
                if changed and not c0:
                    it.Pack(o)
                elif changed:
                    it.Pack(o)
        if changed:
            nfp += 1
            upd.items.add().Pack(f)
    print('footprints', nfp, 'fields', nf)
    if dry or not nfp:
        return
    bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        res = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse')
        bad = [x.status for x in res.updated_items if x.status.code != 1]
        print('updated', len(res.updated_items), 'errors', bad[:3])
        ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = 'Campos de footprint junto a su footprint'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')


if __name__ == '__main__':
    main()
