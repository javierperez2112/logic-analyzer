"""Move whole footprints over IPC: position, pads, graphics and all fields together.
fpmove.py <sock> <ops.json> : ops = [{"move": ref or [refs], "to": [x,y]} | {"move": [refs], "by": [dx,dy]}]"""
import sys, json
from kapi import Api, M, enum
from xform import translate
NM = 1_000_000


def get_fps(api, doc):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
    r = api.call(g, 'kiapi.common.commands.GetItemsResponse'); FI = M('kiapi.board.types.FootprintInstance')
    out = {}
    for a in r.items:
        f = FI(); a.Unpack(f); out[f.reference_field.text.text.text] = f
    return out


def shift(f, dx, dy):
    f.position.x_nm += dx; f.position.y_nm += dy
    for fld in (f.reference_field, f.value_field, f.datasheet_field, f.description_field):
        translate(fld, dx, dy)
    for it in f.definition.items:
        cls = M(it.type_url.split('/')[-1]); o = cls(); it.Unpack(o)
        translate(o, dx, dy); it.Pack(o)


def apply(api, doc, fps, moved, msg):
    upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
    for r in moved:
        upd.items.add().Pack(fps[r])
    bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        res = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse')
        bad = [x.status for x in res.updated_items if x.status.code != 1]
        print('updated', len(res.updated_items), 'errors', bad[:3]); ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = msg
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')


def main():
    api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
    fps = get_fps(api, doc); moved = []
    for op in json.load(open(sys.argv[2])):
        refs = op['move'] if isinstance(op['move'], list) else [op['move']]
        for r in refs:
            f = fps[r]
            if 'to' in op:
                dx = int(round(op['to'][0] * NM)) - f.position.x_nm; dy = int(round(op['to'][1] * NM)) - f.position.y_nm
            else:
                dx, dy = int(round(op['by'][0] * NM)), int(round(op['by'][1] * NM))
            shift(f, dx, dy); moved.append(r)
    apply(api, doc, fps, moved, sys.argv[3] if len(sys.argv) > 3 else 'Mover footprints')


if __name__ == '__main__':
    main()
