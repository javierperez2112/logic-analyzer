"""Sincroniza la placa con el netlist del cambio del canal (DIP AC/DC + atenuador conmutable).

sync_ch.py <sock> <netlist> <pos.json> [--dry]
- borra los footprints que ya no están en el netlist (JP101/JP201) y las pistas/vías de sus redes viejas;
- crea los footprints nuevos en las posiciones de pos.json {ref: [x, y, rot]} (rot se aplica después con kicad_edit);
- actualiza la red de cada pad que cambió (MID, Net-(C101-Pad2), ...).
Ojo: UpdateItems duplica los campos de usuario; deduplicar después (dupf.py + del_ids.py).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import place_board as pb
from place_board import M, enum, NM, translate, modfields
from kapi import Api

PROJ = pb.PROJ


def get(api, doc, kind):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', kind))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items


def build_inst(lib, c, x, y, pinnet):
    r = c['ref']
    FI, Field = M('kiapi.board.types.FootprintInstance'), M('kiapi.board.types.Field')
    FAB = enum('kiapi.board.types.BoardLayer', 'BL_F_Fab')
    d, pads, bb = lib.get(c['fp'])
    dx, dy = int(round(x * NM)), int(round(y * NM))
    inst = FI()
    inst.position.x_nm, inst.position.y_nm = dx, dy
    inst.orientation.value_degrees = 0
    inst.layer = enum('kiapi.board.types.BoardLayer', 'BL_F_Cu')
    inst.definition.CopyFrom(d)
    del inst.definition.items[:]
    for a in d.items:
        o = M(a.type_url.split('/')[-1])(); a.Unpack(o)
        translate(o, dx, dy)
        if o.DESCRIPTOR.name == 'Pad':
            n = pinnet.get((r, o.number))
            if n:
                o.net.name = n
        inst.definition.items.add().Pack(o)
    for fname in ('MPN', 'Manufacturer', 'LCSC'):
        v = c['fields'].get(fname) or c['props'].get(fname)
        if not v:
            continue
        f = Field(); f.name = fname; f.visible = False
        f.text.layer = FAB
        f.text.text.text = v
        f.text.text.position.x_nm, f.text.text.position.y_nm = dx, dy
        f.text.text.attributes.size.x_nm = f.text.text.attributes.size.y_nm = NM
        f.text.text.attributes.stroke_width.value_nm = 150000
        inst.definition.items.add().Pack(f)
    for attr, src, val in (('reference_field', d.reference_field, r), ('value_field', d.value_field, c['value']),
                           ('datasheet_field', d.datasheet_field, c['fields'].get('Datasheet', '')),
                           ('description_field', d.description_field, c['fields'].get('Description', ''))):
        fld = getattr(inst, attr); fld.CopyFrom(src)
        fld.text.text.text = val or ''
        mf = modfields(c['fp']).get({'reference_field': 'Reference', 'value_field': 'Value'}.get(attr))
        if mf:
            (fx, fy, fr, layer, size, thick, hide) = mf
            if attr == 'value_field':
                layer, hide = 'F.Fab', False
            fld.text.layer = enum('kiapi.board.types.BoardLayer', 'BL_' + layer.replace('.', '_'))
            t = fld.text.text
            t.position.x_nm, t.position.y_nm = int(round(fx * NM)), int(round(fy * NM))
            t.attributes.size.x_nm = t.attributes.size.y_nm = int(round(size * NM))
            t.attributes.stroke_width.value_nm = int(round(thick * NM))
            t.attributes.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', 'HA_CENTER')
            t.attributes.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
            t.attributes.visible = not hide
            fld.visible = not hide
        translate(fld, dx, dy)
    inst.attributes.CopyFrom(d.attributes)
    if 'dnp' in c['props']:
        inst.attributes.do_not_populate = True
    for u in [x for x in c['sheet_ts'].split('/') if x] + [c['ts']]:
        inst.symbol_path.path.add().value = u
    inst.symbol_path.path_human_readable = c['sheet']
    return inst


def commit(api, msg, fn):
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    ok = False
    try:
        ok = fn()
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
        ec.message = msg
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
        print(msg, 'commit' if ok else 'DROPPED')


def main():
    sock, netpath, pospath = sys.argv[1:4]
    dry = '--dry' in sys.argv
    comps, pinnet = pb.load_netlist(netpath)
    pos = json.load(open(pospath))
    api = Api(sock); doc = api.board_doc(PROJ); lib = pb.Lib(api, doc)
    FI = M('kiapi.board.types.FootprintInstance')
    fps = {}
    for a in get(api, doc, 'KOT_PCB_FOOTPRINT'):
        f = FI(); a.Unpack(f); fps[f.reference_field.text.text.text] = f
    gone = sorted(r for r in fps if r not in comps and not (r[0] == 'H' and r[1:].isdigit()))
    new = sorted(r for r in comps if r not in fps)
    # pads whose net changed
    Pad = M('kiapi.board.types.Pad')
    changed, oldnets = {}, set()
    for r, f in fps.items():
        if r in gone:
            for it in f.definition.items:
                if it.type_url.endswith('.Pad'):
                    p = Pad(); it.Unpack(p); oldnets.add(p.net.name)
            continue
        for it in f.definition.items:
            if not it.type_url.endswith('.Pad'):
                continue
            p = Pad(); it.Unpack(p)
            want = pinnet.get((r, p.number), '')
            if p.net.name != want:
                changed.setdefault(r, []).append((p.number, p.net.name, want))
                if p.net.name:
                    oldnets.add(p.net.name)
    # old nets that no longer exist at all
    newnames = set(pinnet.values())
    deadnets = sorted(n for n in oldnets if n and n not in newnames)
    print('gone', gone); print('new', new); print('changed', json.dumps(changed, ensure_ascii=False))
    print('dead nets (tracks removed)', deadnets)
    missing = [r for r in new if r not in pos]
    if missing:
        print('sin posicion:', missing); return
    if dry:
        return
    # tracks/vias on dead nets
    kill = [fps[r].id.value for r in gone]
    for kind in ('KOT_PCB_TRACE', 'KOT_PCB_VIA', 'KOT_PCB_ARC'):
        for a in get(api, doc, kind):
            o = M(a.type_url.split('/')[-1])(); a.Unpack(o)
            if o.net.name in deadnets:
                kill.append(o.id.value)

    def step():
        dl = M('kiapi.common.commands.DeleteItems')(); dl.header.document.CopyFrom(doc)
        for k in kill:
            dl.item_ids.add().value = k
        if kill:
            api.call(dl, 'kiapi.common.commands.DeleteItemsResponse')
        print('deleted', len(kill))
        if new:
            ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
            for r in new:
                x, y = pos[r][:2]
                ci.items.add().Pack(build_inst(lib, comps[r], x, y, pinnet))
            res = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
            bad = [(x.status.code, x.status.error_message) for x in res.created_items if x.status.code != 1]
            print('created', len(res.created_items), 'errors', bad)
            if bad:
                return False
        if changed:
            upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
            for r, lst in changed.items():
                f = fps[r]; want = {n: w for n, _, w in lst}
                for it in f.definition.items:
                    if it.type_url.endswith('.Pad'):
                        p = Pad(); it.Unpack(p)
                        if p.number in want:
                            p.net.name = want[p.number]; it.Pack(p)
                upd.items.add().Pack(f)
            res = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse')
            bad = [x.status for x in res.updated_items if x.status.code != 1]
            print('updated', len(res.updated_items), 'errors', bad[:3])
            if bad:
                return False
        return True
    commit(api, 'Canal: DIP AC/DC y atenuador conmutable (sincronizar con el esquematico)', step)


if __name__ == '__main__':
    main()
