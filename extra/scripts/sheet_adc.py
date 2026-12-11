"""Hoja: ADC (2x MS9280), seleccion de entrada del ADC2, disparo (AiP3202) y DAC de referencias (MCP4728)."""
from gen_common import *


def adc(sh, x, y, n):
    """MS9280 centred at (x, y). returns part."""
    cd = COL['adc1'] if n == 1 else COL['adc2']
    u = part(sh, 'ADC', 'instrumento:MS9280', x, y, prefix='U', refpos=(-12.7, -29.5, 'left'), valpos=(-12.7, -27.2, 'left'))
    # data bus: D2..D9 to MCU, D0/D1/OTR unused
    for b in range(2, 10):
        p = u[u.by_name('D%d' % b)[0]]
        labat(sh, p, 'R', 'ADC%d_D%d' % (n, b), L=5.08, kind='global', shape='output', color=cd)
    for nm in ('D0', 'D1', 'OTR'):
        sh.noconn(u[u.by_name(nm)[0]])
    labat(sh, u['15'], 'L', 'ADC%d_CLK' % n, L=25.4, kind='global', shape='input', color=COL['clk'])
    # supplies
    av, md, dv = u['28'], u['23'], u['2']
    ytop = av[1] - 12.7
    sh.wire(av, (av[0], ytop))
    sh.wire(md, (md[0], ytop))
    sh.wire((av[0] - 10.16, ytop), (md[0], ytop))
    pwr(sh, '+3V3A', (av[0] - 10.16, ytop))
    c1 = two(sh, 'C100n', (av[0] - 15.24, ytop), 'D', side='L')
    c2 = two(sh, 'C10u', (av[0] - 22.86, ytop), 'D', side='L')
    sh.wire((av[0] - 22.86, ytop), (av[0] - 10.16, ytop))
    gnd(sh, c1[2]); gnd(sh, c2[2])
    e = stub(sh, dv, (0, -1), 5.08)
    pwr(sh, '+3V3', e)
    sh.wire(e, (e[0] + 7.62, e[1]))
    decap(sh, 'C100n', e[0] + 7.62, e[1])
    # grounds: AVSS / DRVSS
    a, d = u['1'], u['14']
    sh.wire(a, (a[0], a[1] + 2.54), (d[0], d[1] + 2.54))
    sh.wire(d, (d[0], d[1] + 2.54))
    gnd(sh, (a[0], a[1] + 2.54))
    # left GND group: REFSENSE, REFBS, CLAMP, CLAMPIN, STBY, THREE-STATE -> bus
    xb = u['18'][0] - 2.54
    for pin in ('18', '25', '19', '20', '17', '16'):
        sh.wire(u[pin], (xb, u[pin][1]))
    sh.wire((xb, u['18'][1]), (xb, u['16'][1] + 2.54))
    gnd(sh, (xb, u['16'][1] + 2.54))
    # VREF + REFTS (internal 1 V ... 2 V reference, REFSENSE = GND -> VREF = 2 V)
    vr, ts = u['26'], u['21']
    xv = vr[0] - 2.54
    sh.wire(ts, (xv, ts[1]), (xv, vr[1]))
    sh.wire(vr, (vr[0] - 15.24, vr[1]), color=COL['ref'])
    decap(sh, 'C1u', vr[0] - 7.62, vr[1], side='R')
    decap(sh, 'C100n', vr[0] - 15.24, vr[1], side='L')
    # REFTF / REFBF
    tf, bf = u['22'], u['24']
    sh.wire(tf, (tf[0] - 22.86, tf[1]))
    sh.wire(bf, (bf[0] - 17.78, bf[1]))
    two(sh, 'C100n', (tf[0] - 12.7, tf[1]), 'D', side='R')
    two(sh, 'C10u', (tf[0] - 17.78, tf[1]), 'D', side='L')
    decap(sh, 'C100n', tf[0] - 22.86, tf[1], side='L')
    decap(sh, 'C100n', bf[0] - 5.08, bf[1], side='R')
    return u


def ain(sh, u, net_pt, n):
    """33R + 22pF + TP on the analog input; net_pt receives the driven node. returns the input end."""
    p = u['27']
    rx = p[0] - 12.7
    r = two(sh, 'R33', (rx, p[1]), 'R', side='U')
    sh.wire(r[2], p, color=COL['ana'])
    xc = r[2][0] + 2.54
    decap(sh, 'C22p', xc, p[1], side='R')
    tp = part(sh, 'TP', 'Connector:TestPoint', xc + 5.08, p[1] - 5.08, prefix='TP', value='AIN%d' % n,
              refpos=(1.5, -3.0, 'left'), valpos=(1.5, -5.2, 'left'))
    sh.wire(tp['1'], (xc + 5.08, p[1]))
    return r[1]


def build(sh):
    # ---- ADC1 -------------------------------------------------------------
    x1, y1 = 106.68, 88.9
    u1 = adc(sh, x1, y1, 1)
    i1 = ain(sh, u1, None, 1)
    labat(sh, i1, 'L', 'CH1_OUT', L=10.16, kind='global', shape='input', color=COL['ana'])
    sh.rect(25.4, 40.64, 165.1, 132.08, BOX['adc'], 'ADC1 (CH1) - MS9280, 0..2 V')
    sh.text('MODE = AVDD, REFSENSE = GND: referencia interna 2 V,\nentrada 0..2 V (REFTS a VREF, REFBS a GND).\n'
            'D0, D1 y OTR sin uso: el MCU lee D2..D9.', 27.94, 116.84, color=BOX['note'])

    # ---- ADC2 with input selector ------------------------------------------
    x2, y2 = 106.68 + 190.5, 88.9
    u2 = adc(sh, x2, y2, 2)
    i2 = ain(sh, u2, None, 2)
    sw = part(sh, 'SW3157', '74xGxx:74LVC1G3157', i2[0] - 22.86, i2[1] + 0.0, mirror=True, prefix='U',
              refpos=(-4.0, -12.0, 'left'), valpos=(-4.0, 12.5, 'left'))
    sw2 = part(sh, 'SW3157', '74xGxx:74LVC1G3157', i2[0] - 22.86, i2[1] + 33.02, unit=2, ref=sw.ref,
               refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.0, 'left'), hide_value=True)
    sh.wire(sw['4'], i2, color=COL['ana'])
    labat(sh, sw['1'], 'L', 'CH1_OUT', L=7.62, kind='global', shape='input', color=COL['ana'])
    labat(sh, sw['3'], 'L', 'CH2_OUT', L=7.62, kind='global', shape='input', color=COL['ana'])
    s = sw['6']
    sh.wire(s, (s[0] - 17.78, s[1]), color=COL['ctl'])
    sh.label('ILV_SEL', (s[0] - 17.78, s[1]), 'L', 'global', 'input')
    decap(sh, 'R10k', s[0] - 7.62, s[1], side='R')
    v = sw2['5']
    e = stub(sh, v, (0, -1), 2.54)
    pwr(sh, '+3V3A', e)
    sh.wire(e, (e[0] + 7.62, e[1]))
    decap(sh, 'C100n', e[0] + 7.62, e[1])
    pin_gnd(sh, sw2, '2')
    sh.rect(25.4 + 190.5 - 15.24, 40.64, 165.1 + 190.5, 132.08, BOX['adc'], 'ADC2 (CH2 o CH1 intercalado) - MS9280')
    sh.text('ILV_SEL = 0: ADC2 mide CH2.\nILV_SEL = 1: ADC2 mide CH1 (intercalado, reloj en contrafase).\n'
            '10k a GND: arranca en CH2.', 203.2, 116.84, color=BOX['note'])

    # ---- trigger comparators --------------------------------------------------
    xc, yc = 76.2, 172.72
    c1 = part(sh, 'CMP', 'instrumento:AiP3202', xc, yc, unit=1, prefix='U', refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, 6.0, 'left'))
    c2 = part(sh, 'CMP', 'instrumento:AiP3202', xc, yc + 20.32, unit=2, ref=c1.ref, refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, 6.0, 'left'))
    c3 = part(sh, 'CMP', 'instrumento:AiP3202', xc + 30.48, yc + 10.16, unit=3, ref=c1.ref, refpos=(1.0, -1.0, 'left'),
              valpos=(1.0, 1.0, 'left'), hide_value=True)
    for c, ch, thr, trg, pp, pn, po in ((c1, 'CH1_OUT', 'THR1', 'TRIG1', '3', '2', '1'),
                                        (c2, 'CH2_OUT', 'THR2', 'TRIG2', '5', '6', '7')):
        labat(sh, c[pp], 'L', thr, L=7.62, color=COL['ref'])
        labat(sh, c[pn], 'L', ch, L=7.62, kind='global', shape='input', color=COL['ana'])
        labat(sh, c[po], 'R', trg, L=7.62, kind='global', shape='output', color=COL['trig'])
    v = c3['8']
    e = stub(sh, v, (0, -1), 2.54)
    pwr(sh, '+3V3A', e)
    sh.wire(e, (e[0] + 7.62, e[1]))
    decap(sh, 'C100n', e[0] + 7.62, e[1])
    pin_gnd(sh, c3, '4')
    sh.rect(25.4, 152.4, 127.0, 210.82, BOX['adc'], 'Disparo por hardware - AiP3202')
    sh.text('Salida en alto cuando la senal al ADC baja del umbral\n(la senal llega invertida: flanco de subida en la entrada).',
            27.94, 200.66, color=BOX['note'])

    # ---- MCP4728 references -------------------------------------------------
    xd, yd = 182.88, 177.8
    d = part(sh, 'MCP4728', 'Analog_DAC:MCP4728', xd, yd, prefix='U', refpos=(-15.24, -10.5, 'left'), valpos=(-15.24, 13.0, 'left'))
    labat(sh, d['2'], 'L', 'I2C_SCL', L=7.62, kind='global', shape='input', color=COL['i2c'])
    labat(sh, d['3'], 'L', 'I2C_SDA', L=7.62, kind='global', shape='bidirectional', color=COL['i2c'])
    l = d['4']
    sh.wire(l, (l[0] - 2.54, l[1]), (l[0] - 2.54, d['10'][1] + 2.54))
    gnd(sh, (l[0] - 2.54, d['10'][1] + 2.54))
    sh.noconn(d['5'])
    v = d['1']
    e = stub(sh, v, (0, -1), 2.54)
    pwr(sh, '+3V3A', e)
    sh.wire(e, (e[0] + 15.24, e[1]))
    decap(sh, 'C100n', e[0] + 7.62, e[1])
    decap(sh, 'C10u', e[0] + 15.24, e[1])
    pin_gnd(sh, d, '10')
    # VOUTA/B -> 1k + 100nF -> OFFS1/2 ; VOUTC/D -> THR1/2
    pa = d['6']
    ya = pa[1] - 7.62
    sh.wire(pa, (pa[0] + 2.54, pa[1]), (pa[0] + 2.54, ya))
    r = two(sh, 'R1k', (pa[0] + 2.54, ya), 'R', side='U')
    decap(sh, 'C100n', r[2][0] + 5.08, ya)
    sh.wire(r[2], (r[2][0] + 15.24, ya), color=COL['ref'])
    sh.label('OFFS1', (r[2][0] + 15.24, ya), 'R', 'global', 'output')
    pb = d['7']
    sh.wire(pb, (pb[0] + 5.08, pb[1]))
    r = two(sh, 'R1k', (pb[0] + 5.08, pb[1]), 'R', side='U')
    decap(sh, 'C100n', r[2][0] + 12.7, pb[1])
    sh.wire(r[2], (r[2][0] + 22.86, pb[1]), color=COL['ref'])
    sh.label('OFFS2', (r[2][0] + 22.86, pb[1]), 'R', 'global', 'output')
    labat(sh, d['8'], 'R', 'THR1', L=7.62, color=COL['ref'])
    labat(sh, d['9'], 'R', 'THR2', L=7.62, color=COL['ref'])
    sh.rect(139.7, 152.4, 254.0, 210.82, BOX['adc'], 'Referencias - MCP4728 (I2C 0x60)')
    sh.text('A: OFFS1  B: OFFS2  (desplazamiento CH1 / CH2, ~0,5 V)\nC: THR1  D: THR2  (umbral de disparo)',
            142.24, 200.66, color=BOX['note'])
