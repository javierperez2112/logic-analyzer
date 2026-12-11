"""Move each functional group as a rigid block outside the 100x100 outline and redraw its frame and name.

Usage: move_groups.py <sock> plan   -> writes groups_ops.json (kicad_edit move ops) and groups_layout.json
       move_groups.py <sock> frames -> sets every group frame (Dwgs.User) and name (Cmts.User) to the measured boxes
Groups come from plan.json (written by place_board.py).
"""
import sys, os, json
from kapi import Api, M, enum

HERE = os.path.dirname(os.path.abspath(__file__))
NM = 1_000_000
GAP = 6.0
NAMES = {
    'CH1': 'Canal CH1', 'CH2': 'Canal CH2', 'GEN': 'Generador', 'ADC': 'ADC1, ADC2 y referencias',
    'TRG': 'Disparo y referencias (AiP3202, MCP4728)', 'MCU': 'MCU (RP2350B, flash, PSRAM, cristal)',
    'SWD': 'SWD y botones', 'USB': 'USB-C y proteccion', 'LA': 'Analizador logico (J_LA, ESD, 74LVC8T245)',
    'EXP': 'Expansor I2C y LEDs', 'PWR': 'Alimentacion (LDO, LM2776, V+ con INA226)'}
# columns right of the board (x >= 110) and rows below it (y >= 110)
RIGHT = [['LA', 'PWR'], ['ADC', 'TRG', 'EXP'], ['MCU', 'SWD', 'USB']]
BELOW = [['CH1', 'CH2'], ['GEN']]


def measure(api, doc):
    grp = json.load(open(os.path.join(HERE, 'plan.json')))['group']
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
    r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
    FI = M('kiapi.board.types.FootprintInstance')
    ids = {}
    for a in r.items:
        f = FI(); a.Unpack(f); ids[f.id.value] = f.reference_field.text.text.text
    b = M('kiapi.common.commands.GetBoundingBox')(); b.header.document.CopyFrom(doc)
    b.mode = enum('kiapi.common.commands.BoundingBoxMode', 'BBM_ITEM_AND_CHILD_TEXT')
    for i in ids:
        b.items.add().value = i
    br = api.call(b, 'kiapi.common.commands.GetBoundingBoxResponse')
    box = {}
    for k, bx in zip(br.items, br.boxes):
        ref = ids[k.value]; gname = grp[ref]
        x0, y0 = bx.position.x_nm / NM, bx.position.y_nm / NM
        x1, y1 = x0 + bx.size.x_nm / NM, y0 + bx.size.y_nm / NM
        q = box.get(gname)
        box[gname] = (x0, y0, x1, y1) if not q else (min(q[0], x0), min(q[1], y0), max(q[2], x1), max(q[3], y1))
    members = {}
    for ref, gname in grp.items():
        members.setdefault(gname, []).append(ref)
    return box, members


def layout(box):
    tgt = {}
    x = 110.0
    for col in RIGHT:
        y, w = 2.0, 0.0
        for gname in col:
            b = box[gname]; tgt[gname] = (x, y); y += b[3] - b[1] + GAP; w = max(w, b[2] - b[0])
        x += w + GAP
    y0 = 112.0
    x = 0.0
    for col in BELOW:
        y, w = y0, 0.0
        for gname in col:
            b = box[gname]; tgt[gname] = (x, y); y += b[3] - b[1] + GAP; w = max(w, b[2] - b[0])
        x += w + GAP
    return tgt


def main():
    sock, mode = sys.argv[1], sys.argv[2]
    api = Api(sock)
    doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
    box, members = measure(api, doc)
    if mode == 'plan':
        tgt = layout(box)
        ops = [{'move': sorted(members[g]), 'by': [round(tgt[g][0] - box[g][0], 3), round(tgt[g][1] - box[g][1], 3)]}
               for g in tgt]
        json.dump(ops, open(os.path.join(HERE, 'groups_ops.json'), 'w'))
        for g in tgt:
            print(g, 'size %.1f x %.1f' % (box[g][2] - box[g][0], box[g][3] - box[g][1]), '->', tgt[g])
        return
    # frames: update every frame/name on Dwgs.User / Cmts.User by its group name
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_SHAPE'))
    g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_TEXT'))
    r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
    S, T = M('kiapi.board.types.BoardGraphicShape'), M('kiapi.board.types.BoardText')
    dw = enum('kiapi.board.types.BoardLayer', 'BL_Dwgs_User'); cm = enum('kiapi.board.types.BoardLayer', 'BL_Cmts_User')
    byname = {v: k for k, v in NAMES.items()}
    texts, shapes = [], []
    for a in r.items:
        if a.type_url.endswith('BoardText'):
            t = T(); a.Unpack(t)
            if t.layer == cm and t.text.text in byname:
                texts.append(t)
        elif a.type_url.endswith('BoardGraphicShape'):
            s = S(); a.Unpack(s)
            if s.layer == dw and s.shape.HasField('rectangle'):
                shapes.append(s)
    # a frame belongs to the group whose name text sits at its top-left corner
    upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
    used = set()
    for t in texts:
        gname = byname[t.text.text]; b = box[gname]
        tx, ty = t.text.position.x_nm, t.text.position.y_nm
        for s in shapes:
            if s.id.value in used:
                continue
            tl = s.shape.rectangle.top_left
            if abs(tl.x_nm - (tx - 200000)) < 50000 and abs(tl.y_nm - (ty + 600000)) < 50000:
                used.add(s.id.value)
                tl.x_nm, tl.y_nm = int((b[0] - 0.6) * NM), int((b[1] - 0.6) * NM)
                br = s.shape.rectangle.bottom_right
                br.x_nm, br.y_nm = int((b[2] + 0.6) * NM), int((b[3] + 0.6) * NM)
                upd.items.add().Pack(s)
                break
        t.text.position.x_nm, t.text.position.y_nm = int((b[0] - 0.4) * NM), int((b[1] - 1.2) * NM)
        upd.items.add().Pack(t)
    bc = M('kiapi.common.commands.BeginCommit')()
    bcr = api.call(bc, 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        res = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse')
        print('updated', len(res.updated_items), 'frames', len(used), 'texts', len(texts))
        ok = True
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = 'Marcos y nombres de grupo fuera del contorno'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')


if __name__ == '__main__':
    main()
