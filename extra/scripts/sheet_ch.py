"""Hoja reutilizada: canal analogico (CH1 y CH2)."""
from gen_common import *

A = COL['ana']


def build(sh):
    y = 66.04
    # ---------------- input, AC/DC, compensated 1/20 divider, clamp ----------------
    j = part(sh, 'BNC', 'Connector:Conn_Coaxial', 33.02, y, mirror=True, prefix='J', value='BNC',
             refpos=(-2.0, -4.5, 'right'), valpos=(-2.0, -2.3, 'right'))
    pin_gnd(sh, j, '2')
    xin = 43.18
    sh.wire(j['1'], (xin, y), color=A)
    labat(sh, (xin, y), 'D', 'IN', L=10.16, kind='hier', shape='bidirectional')
    cac = two(sh, 'C100nHV', (48.26, y), 'R', side='D')
    sh.wire((xin, y), cac[1], color=A)
    xn = 58.42
    # DIP SW de 2 posiciones (mirror x: posición 1 = pines 1-4 abajo, posición 2 = pines 2-3 arriba)
    sw = part(sh, 'DIP2', 'Switch:SW_DIP_x02', 50.8, y - 10.16, mirror='x', prefix='SW',
              refpos=(0, -4.6, None), valpos=(0, 7.0, None))
    sh.wire(sw['1'], (xin, y), color=A)
    sh.wire(sw['4'], (xn, y), color=A)
    e = stub(sh, sw['2'], (-1, 0), 2.54)
    gnd(sh, e)
    labat(sh, sw['3'], 'R', 'MID', L=2.54, color=A)
    sh.wire(cac[2], (xn, y), color=A)
    r1 = two(sh, 'R475k', (xn + 5.08, y), 'R', side='D')
    r1b = two(sh, 'R475k', (r1[2][0] + 2.54, y), 'R', side='D')
    sh.wire((xn, y), r1[1], color=A)
    sh.wire(r1[2], r1b[1], color=A)
    xatt = r1b[2][0] + 5.08
    c1 = two(sh, 'C10pHV', (xn + 10.16, y - 7.62), 'R', side='U')
    sh.wire((xn + 2.54, y), (xn + 2.54, y - 7.62), c1[1], color=A)
    sh.wire(c1[2], (xatt, y - 7.62), (xatt, y), color=A)
    xd = xatt + 35.56
    sh.wire(r1b[2], (xd, y), color=A)
    # pata de abajo: R49k9 || 180p (+10p DNP) hasta MID; MID -> 2 x 475k || 10p -> GND (puenteada por SW pos. 2)
    ym = y + 7.62
    for k, dx, dn in (('R49k9', 5.08, False), ('C180p', 15.24, False), ('C10p', 25.4, True)):
        c = two(sh, k, (xatt + dx, y), 'D', dnp=dn)
        sh.wire(c[2], (xatt + dx, ym), color=A)
    sh.wire((xatt + 2.54, ym), (xatt + 25.4, ym), color=A)
    sh.label('MID', (xatt + 2.54, ym), 'L')
    ra = two(sh, 'R475k', (xatt + 5.08, ym), 'D', ref='R§13')
    rb = two(sh, 'R475k', ra[2], 'D', ref='R§14')
    gnd(sh, rb[2])
    c2b = two(sh, 'C10pHV', (xatt + 15.24, ym), 'D', ref='C§11')
    gnd(sh, c2b[2])
    d = part(sh, 'BAV199', 'instrumento:BAV199', xd + 5.08, y, prefix='D', refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.2, 'left'))
    sh.wire(d['3'], (xd, y), color=A)
    pwr(sh, '+5VA', stub(sh, d['2'], (0, -1), 2.54))
    pwr(sh, '-5VA', stub(sh, d['1'], (0, 1), 2.54))
    sh.rect(22.86, 40.64, xd + 15.24, 96.52, A, 'Entrada, acople AC/DC y atenuador conmutable ÷20 / ÷2')
    sh.text('SW pos. 1 ON = acople DC.  SW pos. 2 ON = ÷20 (Zin 1 MOhm); OFF = ÷1,95 (Zin 1,95 MOhm).\n'
            'Compensar: R1 x C1 = R2 x (C2 + Cin + Cajuste).  Nodo atenuado: +-1 V a fondo de escala en x1.',
            25.4, 90.17, color=BOX['note'])

    # ---------------- buffer (unit A) and PGA (unit B) ----------------
    xb = xd + 33.02
    ua = part(sh, 'OPA_FE', 'instrumento:AiP8072', xb, y + 2.54, unit=1, prefix='U',
              refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, -8.3, 'left'))
    sh.wire((xd, y), ua['3'], color=A)
    out = ua['1']
    sh.wire(out, (out[0] + 2.54, out[1]), (out[0] + 2.54, out[1] + 7.62), (ua['2'][0] - 2.54, out[1] + 7.62),
            (ua['2'][0] - 2.54, ua['2'][1]), ua['2'], color=A)
    uref = ua.ref
    xp = out[0] + 33.02
    ub = part(sh, 'OPA_FE', 'instrumento:AiP8072', xp, out[1] + 2.54, unit=2, ref=uref,
              refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, -8.3, 'left'))
    sh.wire(out, ub['5'], color=A)
    lab(sh, ub, '6', 'PGA_FB', L=2.54)
    po = ub['7']
    xl = po[0] + 7.62
    sh.wire(po, (xl + 7.62, po[1]), color=A)
    sh.label('PGA_OUT', (xl + 7.62, po[1]), 'R')
    t = [(xl, po[1])]
    for k in ('R499', 'R249', 'R150', 'R100'):
        r = two(sh, k, t[-1], 'D', side='L')
        t.append(r[2])
    gnd(sh, t[-1])
    for i, nm in enumerate(('T1', 'T2', 'T3')):
        labat(sh, t[1 + i], 'R', nm, L=7.62)
    sh.rect(xb - 15.24, 40.64, xl + 25.4, 96.52, A, 'Buffer x1 y ganancia x1 / x2 / x4 / x10')
    sh.text('Ganancia = 1 + Rarriba / Rabajo según la toma\nque elige el 4051 (A0 = salida: x1).',
            xb - 12.7, 88.9, color=BOX['note'])

    # ---------------- level shifter RS8752: Vout = 2*OFFS - PGA_OUT ----------------
    x0s = xl + 27.94
    xs = x0s + 35.56
    ls = part(sh, 'OPA_LS', 'instrumento:RS8752', xs, y + 2.54, unit=1, mirror='x', prefix='U',
              refpos=(-2.0, 6.0, 'left'), valpos=(-2.0, 8.3, 'left'))
    inn, inp, lo = ls['2'], ls['3'], ls['1']
    xn2 = inn[0] - 2.54
    rin = two(sh, 'R1k', (xn2 - 10.16, inn[1]), 'R', side='D')
    sh.wire(rin[2], inn, color=A)
    labat(sh, rin[1], 'L', 'PGA_OUT', L=5.08)
    labat(sh, inp, 'L', 'OFFS', L=17.78, kind='hier', shape='input', color=COL['ref'])
    yf = inn[1] - 7.62
    sh.wire((xn2, inn[1]), (xn2, yf - 7.62))
    rf = two(sh, 'R1k', (xn2 + 2.54, yf), 'R', side='U')
    cf = two(sh, 'C10p', (xn2 + 2.54, yf - 7.62), 'R', side='U', dnp=True)
    sh.wire((xn2, yf), rf[1]); sh.wire((xn2, yf - 7.62), cf[1])
    xo = lo[0] + 2.54
    sh.wire(rf[2], (xo, yf)); sh.wire(cf[2], (xo, yf - 7.62))
    sh.wire((xo, yf - 7.62), (xo, lo[1]))
    labat(sh, lo, 'R', 'OUT', L=12.7, kind='hier', shape='output', color=A)
    sh.rect(x0s, 40.64, xo + 38.1, 96.52, A, 'Desplazador de nivel: V_ADC = 2 OFFS - V_PGA')
    sh.text('OFFS = 0,5 V: V_PGA +-1 V -> 0..2 V\nal ADC (invertida). Cf no montado.', x0s + 2.54, 88.9, color=BOX['note'])

    # ---------------- mux CD74HC4051 ----------------
    xm, ym = 81.28, 142.24
    m = part(sh, 'HC4051', '74xx:74HC4051', xm, ym, prefix='U', refpos=(3.0, -15.0, 'left'), valpos=(3.0, -17.3, 'left'))
    lab(sh, m, '3', 'PGA_FB', L=7.62)
    a0 = m['13']
    rp = two(sh, 'R1k', (a0[0] + 2.54, a0[1]), 'R', side='U')
    sh.wire(a0, rp[1])
    labat(sh, rp[2], 'R', 'PGA_OUT', L=5.08)
    for pin, nm in (('14', 'T1'), ('15', 'T2'), ('12', 'T3')):
        lab(sh, m, pin, nm, L=12.7)
    xg = m['1'][0] + 5.08
    for pin in ('1', '5', '2', '4'):
        sh.wire(m[pin], (xg, m[pin][1]))
    sh.wire((xg, m['1'][1]), (xg, m['4'][1] + 2.54))
    gnd(sh, (xg, m['4'][1] + 2.54))
    # selects: G0 -> S0, G1 -> S1, 10k pull-downs (00 = x1 = +-20 V at power-up)
    s0, s1 = m['11'], m['10']
    sh.wire(s1, (s1[0] - 17.78, s1[1]), color=COL['ctl'])
    sh.label('G1', (s1[0] - 17.78, s1[1]), 'L', 'hier', 'input')
    decap(sh, 'R10k', s1[0] - 7.62, s1[1], side='L')
    sh.wire(s0, (s0[0] - 33.02, s0[1]), color=COL['ctl'])
    sh.label('G0', (s0[0] - 33.02, s0[1]), 'L', 'hier', 'input')
    decap(sh, 'R10k', s0[0] - 25.4, s0[1], side='L')
    s2, en = m['9'], m['6']
    sh.wire(s2, (s2[0] - 2.54, s2[1]), (s2[0] - 2.54, en[1]))
    sh.wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, en[1] + 2.54))
    gnd(sh, (en[0] - 2.54, en[1] + 2.54))
    v = m['16']
    e = stub(sh, v, (0, -1), 10.16)
    pwr(sh, '+3V3A', e)
    sh.wire((v[0], v[1] - 7.62), (v[0] - 7.62, v[1] - 7.62))
    decap(sh, 'C100n', v[0] - 7.62, v[1] - 7.62, side='L')
    pin_gnd(sh, m, '8')
    ve = m['7']
    sh.wire(ve, (ve[0], ve[1] + 2.54), (ve[0] + 15.24, ve[1] + 2.54))
    pwr(sh, '-5VA', (ve[0] + 5.08, ve[1] + 2.54))
    decap(sh, 'C100n', ve[0] + 15.24, ve[1] + 2.54)
    sh.rect(xm - 48.26, 109.22, xm + 38.1, 177.8, A, 'Selector de ganancia CD74HC4051')
    sh.text('G1 G0: 00 = x1 (+-20 V)   01 = x2 (+-10 V)\n       10 = x4 (+-5 V)    11 = x10 (+-2 V)\n'
            'A0 por 1k: protege al 4051 de los +-5 V del PGA.', xm - 45.72, 168.0, color=BOX['note'])

    # ---------------- spare RS8752 half and op-amp supplies ----------------
    xq, yq = 152.4, 137.16
    lb = part(sh, 'OPA_LS', 'instrumento:RS8752', xq, yq, unit=2, ref=ls.ref, refpos=(-2.0, -6.0, 'left'),
              valpos=(-2.0, -8.3, 'left'))
    e = stub(sh, lb['5'], (-1, 0), 5.08)
    sh.wire(e, (e[0], e[1] + 5.08))
    gnd(sh, (e[0], e[1] + 5.08))
    o = lb['7']
    sh.wire(o, (o[0] + 2.54, o[1]), (o[0] + 2.54, o[1] + 7.62), (lb['6'][0] - 2.54, o[1] + 7.62),
            (lb['6'][0] - 2.54, lb['6'][1]), lb['6'])
    power_unit(sh, 'OPA_LS', 'instrumento:RS8752', ls.ref, xq + 27.94, yq, '+3V3A', None)
    power_unit(sh, 'OPA_FE', 'instrumento:AiP8072', uref, xq + 53.34, yq, '+5VA', '-5VA')
    sh.rect(xq - 15.24, 109.22, xq + 71.12, 177.8, BOX['note'], 'Mitad libre y alimentación')


def power_unit(sh, key, libid, ref, x, y, vp, vn):
    u = part(sh, key, libid, x, y, unit=3, ref=ref, refpos=(-2.0, 0, 'right'), valpos=(2.0, 1.0, 'left'), hide_value=True)
    top, bot = u['8'], u['4']
    e = stub(sh, top, (0, -1), 7.62)
    pwr(sh, vp, e)
    sh.wire((top[0], top[1] - 2.54), (top[0] + 7.62, top[1] - 2.54))
    decap(sh, 'C100n', top[0] + 7.62, top[1] - 2.54)
    if vn is None:
        gnd(sh, stub(sh, bot, (0, 1), 2.54))
    else:
        e = stub(sh, bot, (0, 1), 7.62)
        pwr(sh, vn, e)
        sh.wire((bot[0], bot[1] + 2.54), (bot[0] + 7.62, bot[1] + 2.54))
        decap(sh, 'C100n', bot[0] + 7.62, bot[1] + 2.54)
    return u
