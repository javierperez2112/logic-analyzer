"""Project symbol library (instrumento.kicad_sym) and the two footprints KiCad lacks."""
import os, copy
import kilib
from kilib import make_ic, flatten, rename, set_prop
from sexp import Sym, find, findall


def opamp(name, fp, desc):
    s = flatten('Amplifier_Operational', 'OPA2189xD')
    rename(s, name)
    set_prop(s, 'Value', name); set_prop(s, 'Footprint', fp); set_prop(s, 'Description', desc)
    set_prop(s, 'Datasheet', '')
    return s


def comparator(name, fp, desc):
    s = flatten('Comparator', 'LM393')
    rename(s, name)
    set_prop(s, 'Value', name); set_prop(s, 'Footprint', fp); set_prop(s, 'Description', desc)
    set_prop(s, 'Datasheet', '')
    for u in findall(s, 'symbol'):
        for p in findall(u, 'pin'):
            if p[1] == 'open_collector':
                p[1] = Sym('output')
    return s


def copy_as(lib, src, name, fp, desc):
    s = flatten(lib, src)
    rename(s, name)
    set_prop(s, 'Value', name); set_prop(s, 'Footprint', fp); set_prop(s, 'Description', desc)
    return s


def bav199():
    name = 'BAV199'
    def poly(pts, fill='none'):
        return [Sym('polyline'), [Sym('pts')] + [[Sym('xy'), x, y] for x, y in pts],
                [Sym('stroke'), [Sym('width'), 0.254], [Sym('type'), Sym('default')]],
                [Sym('fill'), [Sym('type'), Sym(fill)]]]
    s = [Sym('symbol'), name,
         [Sym('pin_numbers'), [Sym('hide'), Sym('yes')]],
         [Sym('pin_names'), [Sym('offset'), 0], [Sym('hide'), Sym('yes')]],
         [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
         kilib._prop('Reference', 'D', 2.54, 3.81, justify='left'),
         kilib._prop('Value', 'BAV199', 2.54, -3.81, justify='left'),
         kilib._prop('Footprint', 'Package_TO_SOT_SMD:SOT-23', 0, 0, hide=True),
         kilib._prop('Datasheet', '', 0, 0, hide=True),
         kilib._prop('Description', 'Doble diodo serie de baja fuga (1 = anodo, 2 = catodo, 3 = comun), SOT-23', 0, 0, hide=True)]
    g = [Sym('symbol'), name + '_0_1',
         # lower diode, anode (pin 1) at bottom, cathode toward middle
         poly([(-1.27, -2.54), (1.27, -2.54), (0, -0.762), (-1.27, -2.54)], 'outline'),
         poly([(-1.27, -0.762), (1.27, -0.762)]),
         # upper diode
         poly([(-1.27, 0.762), (1.27, 0.762), (0, 2.54), (-1.27, 0.762)], 'outline'),
         poly([(-1.27, 2.54), (1.27, 2.54)]),
         poly([(0, -0.762), (0, 0.762)]),
         [Sym('circle'), [Sym('center'), 0, 0], [Sym('radius'), 0.254],
          [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('fill'), [Sym('type'), Sym('outline')]]]]
    u = [Sym('symbol'), name + '_1_1',
         kilib._pin('passive', 0, -5.08, 90, 2.54, 'A', 1),
         kilib._pin('passive', 0, 5.08, 270, 2.54, 'K', 2),
         kilib._pin('passive', -5.08, 0, 0, 5.08, 'C', 3)]
    s += [g, u, [Sym('embedded_fonts'), Sym('no')]]
    return s


def ms9280():
    L, R, T, B = 'L', 'R', 'T', 'B'
    pins = [
        (27, 'AIN', 'input', L, 22.86), (15, 'CLK', 'input', L, 12.7),
        (26, 'VREF', 'passive', L, 7.62), (21, 'REFTS', 'passive', L, 5.08),
        (22, 'REFTF', 'passive', L, -5.08), (24, 'REFBF', 'passive', L, -10.16),
        (18, 'REFSENSE', 'passive', L, -17.78), (25, 'REFBS', 'passive', L, -20.32),
        (19, 'CLAMP', 'input', L, -22.86), (20, 'CLAMPIN', 'input', L, -25.4),
        (17, 'STBY', 'input', L, -27.94), (16, 'THREE-STATE', 'input', L, -30.48),
        (12, 'D9', 'output', R, 15.24), (11, 'D8', 'output', R, 12.7), (10, 'D7', 'output', R, 10.16),
        (9, 'D6', 'output', R, 7.62), (8, 'D5', 'output', R, 5.08), (7, 'D4', 'output', R, 2.54),
        (6, 'D3', 'output', R, 0), (5, 'D2', 'output', R, -2.54), (4, 'D1', 'output', R, -5.08),
        (3, 'D0', 'output', R, -7.62), (13, 'OTR', 'output', R, -12.7),
        (23, 'MODE', 'input', T, 0), (28, 'AVDD', 'power_in', T, -5.08), (2, 'DRVDD', 'power_in', T, 5.08),
        (1, 'AVSS', 'power_in', B, 2.54), (14, 'DRVSS', 'power_in', B, 7.62)]
    return make_ic('MS9280', 'U', 'MS9280', 'Package_SO:SSOP-28_5.3x10.2mm_P0.65mm',
                   'ADC 10 bit 35 MS/s (equivalente AD9280), SSOP-28 208 mil', (-12.7, -33.02, 12.7, 25.4), pins)


def ms9708():
    L, R, T, B = 'L', 'R', 'T', 'B'
    pins = [(i + 1, 'DB%d' % (7 - i), 'input', L, 20.32 - 2.54 * i) for i in range(8)]
    pins += [(28, 'CLOCK', 'input', L, -2.54), (15, 'SLEEP', 'input', L, -7.62),
             (22, 'IOUTA', 'output', R, 20.32), (21, 'IOUTB', 'output', R, 15.24),
             (17, 'REFIO', 'passive', R, 5.08), (18, 'FSADJ', 'passive', R, -2.54),
             (19, 'COMP1', 'passive', R, -12.7), (23, 'COMP2', 'passive', R, -17.78),
             (24, 'AVDD', 'power_in', T, -2.54), (27, 'DVDD', 'power_in', T, 2.54),
             (20, 'ACOM', 'power_in', B, -12.7), (26, 'DCOM', 'power_in', B, -10.16), (16, 'REFLO', 'passive', B, -7.62)]
    for i, n in enumerate([9, 10, 11, 12, 13, 14, 25]):
        pins.append((n, 'NC', 'passive', B, -5.08 + 2.54 * i))
    return make_ic('MS9708', 'U', 'MS9708', 'Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm',
                   'DAC 8 bit 125 MS/s, salida en corriente (equivalente AD9708), TSSOP-28. NC (9-14, 25) a GND segun hoja de datos',
                   (-15.24, -22.86, 15.24, 22.86), pins)


def build(projdir):
    syms = {}
    syms['instrumento:MS9280'] = ms9280()
    syms['instrumento:MS9708'] = ms9708()
    syms['instrumento:BAV199'] = bav199()
    syms['instrumento:AiP8072'] = opamp('AiP8072', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Operacional doble 62 MHz, +-6 V max, SOP-8')
    syms['instrumento:LMH6643'] = opamp('LMH6643', 'Package_SO:VSSOP-8_3x3mm_P0.65mm', 'Operacional doble 130 MHz RRO, VSSOP-8')
    syms['instrumento:RS8752'] = opamp('RS8752', 'Package_SO:MSOP-8_3x3mm_P0.65mm', 'Operacional doble RRIO 5,5 V, MSOP-8')
    syms['instrumento:AiP3202'] = comparator('AiP3202', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Comparador doble push-pull 50 ns, SOP-8')
    syms['instrumento:XL9535'] = copy_as('Interface_Expansion', 'TCA9535PWR', 'XL9535', 'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',
                                          'Expansor I2C de 16 bits (pinout TCA9535), TSSOP-24')
    syms['instrumento:P25Q16H'] = copy_as('Memory_Flash', 'W25Q32JVSS', 'P25Q16H', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
                                           'Flash QSPI 16 Mbit, SOP-8 150 mil')
    for nm, tpl in (('+3V3A', 'VDD'), ('DVDD', 'VDD'), ('V+', 'VDD'), ('VIO', 'VDD'), ('-5VA', 'VSS')):
        syms['instrumento:' + nm] = kilib.make_power(nm, tpl)
    libsyms = []
    for k, s in syms.items():
        c = copy.deepcopy(s)
        c[1] = k.split(':')[1]
        libsyms.append(c)
    kilib.write_lib(os.path.join(projdir, 'instrumento.kicad_sym'), libsyms)
    # footprints
    fpdir = os.path.join(projdir, 'instrumento.pretty')
    os.makedirs(fpdir, exist_ok=True)
    open(os.path.join(fpdir, 'BNC_Kinghelm_KH-BNC50-3511_Horizontal.kicad_mod'), 'w', newline='\n').write(BNC_FP)
    open(os.path.join(fpdir, 'L_Abracon_AOTA-B201610.kicad_mod'), 'w', newline='\n').write(L_FP)
    return syms


def _line(x0, y0, x1, y1, layer, w):
    return '\t(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))\n' % (x0, y0, x1, y1, w, layer)


def _rect(x0, y0, x1, y1, layer, w):
    return ''.join(_line(*a, layer, w) for a in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)))


def _txt(kind, s, x, y, layer, hide=False):
    return '\t(property "%s" "%s" (at %g %g 0) (layer "%s")%s (effects (font (size 1 1) (thickness 0.15))))\n' % (
        kind, s, x, y, layer, ' (hide yes)' if hide else '')


# KH-BNC50-3511 (pads from the fab's own land pattern: centre 1.0 drill, ground 2.5 mm beside it,
# two 2.2 mm mounting pegs 10.1 mm apart, 5.05 mm behind the pins). Origin = centre pin.
BNC_FP = ('(footprint "BNC_Kinghelm_KH-BNC50-3511_Horizontal"\n\t(version 20241229)\n\t(generator "instrumento")\n'
          '\t(layer "F.Cu")\n\t(descr "BNC hembra 50 ohm a 90 grados, Kinghelm KH-BNC50-3511; pads segun el patron del fabricante")\n'
          '\t(tags "BNC coaxial")\n'
          + _txt('Reference', 'REF**', 0, -4.5, 'F.SilkS') + _txt('Value', 'KH-BNC50-3511', 0, 16, 'F.Fab')
          + '\t(attr through_hole)\n'
          # cuerpo -1,6..12,9 mm y caño hasta 28,9 mm (medido sobre el STEP del fabricante, alineado por pines y pernos)
          + _rect(-7.4, -1.6, 7.4, 12.9, 'F.Fab', 0.1)
          + _rect(-6.0, 12.9, 6.0, 21.0, 'F.Fab', 0.1)
          + _rect(-4.8, 21.0, 4.8, 28.9, 'F.Fab', 0.1)
          + _rect(-7.6, -1.8, 7.6, 13.1, 'F.SilkS', 0.12)
          + _rect(-7.9, -2.1, 7.9, 29.2, 'F.CrtYd', 0.05)
          + '\t(pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 1) (layers "*.Cu" "*.Mask"))\n'
          '\t(pad "2" thru_hole circle (at 2.5 0) (size 1.6 1.6) (drill 1) (layers "*.Cu" "*.Mask"))\n'
          '\t(pad "2" thru_hole circle (at -5.05 5.05) (size 2.6 2.6) (drill 2.2) (layers "*.Cu" "*.Mask"))\n'
          '\t(pad "2" thru_hole circle (at 5.05 5.05) (size 2.6 2.6) (drill 2.2) (layers "*.Cu" "*.Mask"))\n'
          '\t(embedded_fonts no)\n'
          # 3D: STEP del catalogo del fab; alineado con un render desde abajo (pines y pernos en sus agujeros)
          '	(model "${KIPRJMOD}/instrumento.3dshapes/BNC_Kinghelm_KH-BNC50-3511_Horizontal.step" (offset (xyz 0 -16.1 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 180)))\n'
          ')\n')

# AOTA-B201610S3R3-101-T: recommended land 1.0 x 1.6 mm pads, 1.0 mm gap (Abracon datasheet rev A).
L_FP = ('(footprint "L_Abracon_AOTA-B201610"\n\t(version 20241229)\n\t(generator "instrumento")\n'
        '\t(layer "F.Cu")\n\t(descr "Inductor Abracon AOTA-B201610 (2016 metrico), patron recomendado; punto de polaridad en serigrafia junto al pad 1")\n'
        '\t(tags "inductor polarizado RP2350")\n'
        + _txt('Reference', 'REF**', 0, -1.9, 'F.SilkS') + _txt('Value', 'AOTA-B201610S3R3-101-T', 0, 1.9, 'F.Fab')
        + '\t(attr smd)\n'
        + _rect(-1.0, -0.8, 1.0, 0.8, 'F.Fab', 0.1)
        + _rect(-1.75, -1.05, 1.75, 1.05, 'F.CrtYd', 0.05)
        + '\t(fp_circle (center -2.0 -1.0) (end -1.85 -1.0) (stroke (width 0.3) (type solid)) (fill yes) (layer "F.SilkS"))\n'
        '\t(pad "1" smd rect (at -1 0) (size 1 1.6) (layers "F.Cu" "F.Paste" "F.Mask"))\n'
        '\t(pad "2" smd rect (at 1 0) (size 1 1.6) (layers "F.Cu" "F.Paste" "F.Mask"))\n'
        '\t(embedded_fonts no)\n'
        '	(model "${KIPRJMOD}/instrumento.3dshapes/L_Abracon_AOTA-B201610.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n'
        ')\n')
