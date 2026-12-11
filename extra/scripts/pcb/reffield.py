"""Mueve u oculta la referencia (F.SilkS) de footprints por IPC.
reffield.py <sock> <ops.json> : {"R101": {"at": [x, y]}, "R105": {"hide": true}}
Ojo: UpdateItems duplica los campos de usuario; deduplicar después (dupf.py + del_ids.py)."""
import sys, json
from kapi import Api, M, enum
from fpmove import get_fps, apply
NM = 1_000_000


def main():
    api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
    fps = get_fps(api, doc); ops = json.load(open(sys.argv[2], encoding='utf8'))
    for r, op in ops.items():
        f = fps[r].reference_field
        if 'at' in op:
            f.text.text.position.x_nm = int(round(op['at'][0] * NM))
            f.text.text.position.y_nm = int(round(op['at'][1] * NM))
        if op.get('fab'):
            f.text.layer = enum('kiapi.board.types.BoardLayer', 'BL_F_Fab')
        if op.get('hide'):
            f.visible = False; f.text.text.attributes.visible = False
    apply(api, doc, fps, list(ops), 'Referencias de serigrafia de CH1')


if __name__ == '__main__':
    main()
