"""Genera el proyecto KiCad boards/instrumento/instrumento.* desde las hojas sheet_*.py."""
import os, sys, json, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisch, gen_lib, gen_common
from kisch import Sym, U
from sexp import dump
from gen_common import *
import sheet_mcu, sheet_power, sheet_la, sheet_ch, sheet_adc, sheet_gen

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PROJ = os.path.join(ROOT, 'boards', 'instrumento')
NAME = 'instrumento'
DATE = '2026-12-11'


def fx(sz=1.27, justify=None):
    e = [Sym('effects'), [Sym('font'), [Sym('size'), sz, sz]]]
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    return e


class Block:
    """hierarchical sheet symbol on the root sheet."""
    def __init__(self, key, name, fname, x, y, w, pins, page):
        self.key, self.name, self.fname, self.x, self.y, self.w = key, name, fname, x, y, w
        self.pins = pins          # [(name, shape, side, global_net)]
        self.page = page
        nl = max(sum(1 for p in pins if p[2] == 'L'), sum(1 for p in pins if p[2] == 'R'))
        self.h = max(10.16, 2.54 * (nl + 1))
        self.uuid = U('block', key)

    def pin_pt(self, i):
        name, shape, side, net = self.pins[i]
        k = sum(1 for p in self.pins[:i] if p[2] == side)
        y = self.y + 2.54 * (k + 1)
        x = self.x + (self.w if side == 'R' else 0)
        return (x, y)

    def sexp(self, root_uuid):
        s = [Sym('sheet'), [Sym('at'), self.x, self.y], [Sym('size'), self.w, self.h],
             [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
             [Sym('dnp'), Sym('no')],
             [Sym('stroke'), [Sym('width'), 0.1524], [Sym('type'), Sym('solid')]],
             [Sym('fill'), [Sym('color'), 255, 255, 225, 1]],
             [Sym('uuid'), self.uuid],
             [Sym('property'), 'Sheetname', self.name, [Sym('at'), self.x, self.y - 0.7, 0], fx(1.524, 'left bottom')],
             [Sym('property'), 'Sheetfile', self.fname, [Sym('at'), self.x, self.y + self.h + 0.6, 0], fx(1.27, 'left top')]]
        for i, (name, shape, side, net) in enumerate(self.pins):
            px, py = self.pin_pt(i)
            s.append([Sym('pin'), name, Sym(shape), [Sym('at'), px, py, 0 if side == 'R' else 180],
                      [Sym('uuid'), U('blockpin', self.key, name)], fx(1.27, 'right' if side == 'R' else 'left')])
        s.append([Sym('instances'), [Sym('project'), NAME, [Sym('path'), '/' + root_uuid, [Sym('page'), str(self.page)]]]])
        return s


def main():
    syms = gen_lib.build(PROJ)
    gen_common.LIBSYMS.update(syms)
    root_uuid = U('root', NAME)

    sheets = [
        # key, title, file, base, paper, builder
        ('mcu', 'MCU RP2350B, USB, memoria y expansor', 'mcu.kicad_sch', '3', 'A2', sheet_mcu.build),
        ('power', 'Alimentacion', 'alimentacion.kicad_sch', '4', 'A3', sheet_power.build),
        ('la', 'Analizador logico (16 canales)', 'analizador.kicad_sch', '5', 'A2', sheet_la.build),
        ('ch', 'Canal analogico (CH1 y CH2)', 'canal.kicad_sch', '§', 'A3', sheet_ch.build),
        ('adc', 'ADC, disparo y referencias', 'adc.kicad_sch', '6', 'A3', sheet_adc.build),
        ('gen', 'Generador de senales', 'generador.kicad_sch', '7', 'A3', sheet_gen.build),
    ]
    built = {}
    for key, title, fname, base, paper, fn in sheets:
        sh = S(fname, title, base, paper=paper, comment='instrumento USB: analizador logico + osciloscopio + generador')
        fn(sh)
        built[key] = sh

    # ---- root sheet -----------------------------------------------------------
    root = S(NAME + '.kicad_sch', 'Instrumento USB - hoja raiz', '0', paper='A3',
             comment='RP2350B: analizador logico 16 canales, osciloscopio 2 canales, generador')
    ch_pins = lambda n: [('IN', 'bidirectional', 'R', 'CH%d_IN' % n), ('G0', 'input', 'R', 'CH%d_G0' % n),
                         ('G1', 'input', 'R', 'CH%d_G1' % n), ('OFFS', 'input', 'R', 'OFFS%d' % n),
                         ('OUT', 'output', 'R', 'CH%d_OUT' % n)]
    blocks = [
        Block('mcu', 'MCU y USB', 'mcu.kicad_sch', 50.8, 50.8, 50.8, [], 2),
        Block('power', 'Alimentacion', 'alimentacion.kicad_sch', 50.8, 81.28, 50.8, [], 3),
        Block('la', 'Analizador logico', 'analizador.kicad_sch', 50.8, 111.76, 50.8, [], 4),
        Block('ch1', 'Canal CH1', 'canal.kicad_sch', 177.8, 50.8, 38.1, ch_pins(1), 5),
        Block('ch2', 'Canal CH2', 'canal.kicad_sch', 177.8, 88.9, 38.1, ch_pins(2), 6),
        Block('adc', 'ADC y disparo', 'adc.kicad_sch', 50.8, 142.24, 50.8, [], 7),
        Block('gen', 'Generador', 'generador.kicad_sch', 50.8, 172.72, 50.8, [], 8),
    ]
    for b in blocks:
        for i, (name, shape, side, net) in enumerate(b.pins):
            p = b.pin_pt(i)
            e = (p[0] + 12.7, p[1])
            root.wire(p, e)
            gshape = {'bidirectional': 'bidirectional', 'input': 'input', 'output': 'output'}[shape]
            root.label(net, e, 'R', 'global', gshape)
        root.sheets.append(b.sexp(root_uuid))
    root.text('Instrumento USB con RP2350B', 50.8, 25.4, sz=3.0, bold=True)
    root.text('Hojas: MCU y USB (GPIO segun DISENO.md), alimentacion, analizador logico,\n'
              'dos instancias de la misma hoja de canal analogico, ADC/disparo y generador.\n'
              'Las redes entre hojas son etiquetas globales; los canales usan pines jerarquicos.\n'
              'Referencias por hoja: CH1 1xx, CH2 2xx, MCU 3xx, alimentacion 4xx,\n'
              'analizador 5xx, ADC 6xx, generador 7xx.', 50.8, 205.74, sz=1.5)

    out = lambda sh, insts, is_root=False: dump(sh.to_sexp(insts, root_uuid, is_root=is_root, date=DATE)) + '\n'
    files = {}
    files[NAME + '.kicad_sch'] = out(root, [('/' + root_uuid, lambda r: r)], True)
    bmap = {b.key: b for b in blocks}
    for key, title, fname, base, paper, fn in sheets:
        sh = built[key]
        if key == 'ch':
            insts = [('/%s/%s' % (root_uuid, bmap['ch1'].uuid), lambda r: r.replace('§', '1')),
                     ('/%s/%s' % (root_uuid, bmap['ch2'].uuid), lambda r: r.replace('§', '2'))]
        else:
            insts = [('/%s/%s' % (root_uuid, bmap[key].uuid), lambda r: r)]
        files[fname] = out(sh, insts)
    os.makedirs(PROJ, exist_ok=True)
    for f, txt in files.items():
        open(os.path.join(PROJ, f), 'w', encoding='utf-8', newline='\n').write(txt)

    open(os.path.join(PROJ, 'sym-lib-table'), 'w', newline='\n').write(
        '(sym_lib_table\n  (version 7)\n  (lib (name "instrumento")(type "KiCad")(uri "${KIPRJMOD}/instrumento.kicad_sym")'
        '(options "")(descr "Simbolos propios del instrumento"))\n)\n')
    open(os.path.join(PROJ, 'fp-lib-table'), 'w', newline='\n').write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "instrumento")(type "KiCad")(uri "${KIPRJMOD}/instrumento.pretty")'
        '(options "")(descr "Huellas propias del instrumento"))\n)\n')
    pro = os.path.join(PROJ, NAME + '.kicad_pro')
    pj = {'meta': {'filename': NAME + '.kicad_pro', 'version': 3},
          'sheets': [[root_uuid, 'Root']] + [[b.uuid, b.name] for b in blocks],
          'text_variables': {}, 'boards': [],
          'libraries': {'pinned_footprint_libs': [], 'pinned_symbol_libs': []},
          'schematic': {'legacy_lib_dir': '', 'legacy_lib_list': []}}
    if os.path.exists(pro):
        try:
            old = json.load(open(pro, encoding='utf-8'))
            old['sheets'] = pj['sheets']
            pj = old
        except Exception:
            pass
    json.dump(pj, open(pro, 'w', encoding='utf-8', newline='\n'), indent=2)
    pcb = os.path.join(PROJ, NAME + '.kicad_pcb')
    if not os.path.exists(pcb):
        open(pcb, 'w', newline='\n').write(PCB)
    print('ok', ', '.join(files))


PCB = '''(kicad_pcb
\t(version 20261031)
\t(generator "pcbnew")
\t(generator_version "10.99")
\t(general
\t\t(thickness 1.6)
\t\t(legacy_teardrops no)
\t)
\t(paper "A4")
\t(layers
\t\t(0 "F.Cu" signal)
\t\t(2 "B.Cu" signal)
\t\t(9 "F.Adhes" user "F.Adhesive")
\t\t(11 "B.Adhes" user "B.Adhesive")
\t\t(13 "F.Paste" user)
\t\t(15 "B.Paste" user)
\t\t(5 "F.SilkS" user "F.Silkscreen")
\t\t(7 "B.SilkS" user "B.Silkscreen")
\t\t(1 "F.Mask" user)
\t\t(3 "B.Mask" user)
\t\t(17 "Dwgs.User" user "User.Drawings")
\t\t(19 "Cmts.User" user "User.Comments")
\t\t(21 "Eco1.User" user "User.Eco1")
\t\t(23 "Eco2.User" user "User.Eco2")
\t\t(25 "Edge.Cuts" user)
\t\t(27 "Margin" user)
\t\t(31 "F.CrtYd" user "F.Courtyard")
\t\t(29 "B.CrtYd" user "B.Courtyard")
\t\t(35 "F.Fab" user)
\t\t(33 "B.Fab" user)
\t)
\t(setup
\t\t(pad_to_mask_clearance 0)
\t)
\t(net 0 "")
\t(embedded_fonts no)
)
'''

if __name__ == '__main__':
    main()
