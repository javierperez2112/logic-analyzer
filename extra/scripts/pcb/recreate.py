"""Recreate rotated footprints so their reference reads at 0 deg (the API ignores field angles on update).
Takes each footprint as GetItems returns it (absolute geometry, rotation kept), gives it and its items new
ids, sets the reference angle, deletes the old one and creates the copy, all in one commit.
Usage: recreate.py <sock> <angle> REF [REF...]"""
import sys, uuid
from kapi import Api, M, enum
from fpmove import get_fps


def renew(msg):
    for f, v in msg.ListFields():
        if f.message_type is None:
            continue
        if f.name == 'id' and f.message_type.full_name == 'kiapi.common.types.KIID':
            v.value = str(uuid.uuid4()); continue
        if f.message_type.full_name == 'google.protobuf.Any':
            items = v if f.label == f.LABEL_REPEATED else [v]
            for it in items:
                cls = M(it.type_url.split('/')[-1]); o = cls(); it.Unpack(o); renew(o); it.Pack(o)
            continue
        if f.label == f.LABEL_REPEATED:
            for x in v:
                renew(x)
        else:
            renew(v)


def main():
    api = Api(sys.argv[1]); ang = float(sys.argv[2]); refs = sys.argv[3:]
    doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
    fps = get_fps(api, doc)
    old = [fps[r].id.value for r in refs]
    ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
    for r in refs:
        f = fps[r]
        renew(f)
        f.reference_field.text.text.attributes.angle.value_degrees = ang
        ci.items.add().Pack(f)
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in old:
        d.item_ids.add().value = i
    bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        dr = api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
        cr = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
        bad = [(i, x.status.code, x.status.error_message) for i, x in enumerate(cr.created_items) if x.status.code != 1]
        print('deleted', len(dr.deleted_items), 'created', len(cr.created_items), 'errors', bad[:5]); ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = 'Referencias horizontales en footprints rotados'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')


if __name__ == '__main__':
    main()
