"""Hoja reutilizada: canal analogico (CH1 y CH2)."""
from gen_common import *

A = COL['ana']


def build(sh):
    y = 76.2
    # BNC
    j = part(sh, 'BNC', 'Connector:Conn_Coaxial', 25.4, y, mirror=True, prefix='J', value='BNC',
             refpos=(-2.0, -4.5, 'right'), valpos=(-2.0, -2.3, 'right'))
    pin_gnd(sh, j, '2')
    xin = 38.1
    sh.wire(j['1'], (xin, y), color=A)
    sh.wire((xin, y), (xin, y + 10.16), color=A)
    sh.label('IN', (xin, y + 10.16), 'D', 'hier', 'bidirectional')
    # AC/DC: cap with jumper in parallel (jumper on = DC)
    cac = two(sh, 'C100nHV', (43.18, y), 'R', side='D')
    sh.wire((xin, y), cac[1], color=A)
    jp = part(sh, 'H2', 'Jumper:Jumper_2_Bridged', 46.99 - 0.0, y - 7.62, prefix='JP', value='AC/DC (puesto = DC)',
              refpos=(0, -2.5, None), valpos=(0, -4.7, None))
    xdiv = 53.34
    sh.wire((40.64, y), (40.64, y - 7.62), jp['1'], color=A)
    sh.wire(jp['2'], (xdiv, y - 7.62), (xdiv, y), color=A)
    sh.wire(cac[2], (xdiv, y), color=A)
    # divider 2 x 475k || 10 pF  /  49k9 || 180 pF (+ DNP trim)
    r1 = two(sh, 'R475k', (58.42, y), 'R', side='D')
    r1b = two(sh, 'R475k', (r1[2][0] + 2.54, y), 'R', side='D')
    sh.wire((xdiv, y), r1[1], color=A)
    sh.wire(r1[2], r1b[1], color=A)
    xatt = r1b[2][0] + 5.08
    sh.wire(r1b[2], (xatt + 30.48, y), color=A)
    c1 = two(sh, 'C10pHV', (64.77 - 0.0, y - 7.62), 'R', side='U')
    sh.wire((55.88, y), (55.88, y - 7.62), c1[1], color=A)
    sh.wire(c1[2], (xatt, y - 7.62), (xatt, y), color=A)
    x2 = xatt + 5.08
    decap(sh, 'R49k9', x2, y)
    decap(sh, 'C180p', x2 + 10.16, y)
    decap(sh, 'C10p', x2 + 20.32, y, dnp=True, value='ajuste')
    # clamp BAV199
    xd = xatt + 30.48
    d = part(sh, 'BAV199', 'instrumento:BAV199', xd + 5.08, y, prefix='D', refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.2, 'left'))
    e = stub(sh, d['2'], (0, -1), 2.54)
    pwr(sh, '+5VA', e)
    e = stub(sh, d['1'], (0, 1), 2.54)
    pwr(sh, '-5VA', e)
    sh.rect(17.78, 55.88, xd + 15.24, 104.14, A, 'Entrada 1 MOhm, acople AC/DC y atenuador 1/20')
    sh.text('Compensar: R1 x C1 = R2 x (C2 + Cin + Cajuste).\nNodo atenuado: +-1 V a fondo de escala x1.', 20.32, 95.0, color=BOX['note'])

    # buffer (unit A) and PGA (unit B)
    xb, yb = xd + 30.48, y + 2.54
    ua = part(sh, 'OPA_FE', 'instrumento:AiP8072', xb, yb, unit=1, prefix='U', refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, 6.0, 'left'))
    sh.wire(d['3'], (xd, y), color=A)
    sh.wire((xd, y), ua['3'], color=A)
    out = ua['1']
    sh.wire(out, (out[0] + 2.54, out[1]), (out[0] + 2.54, out[1] + 7.62), (ua['2'][0] - 2.54, out[1] + 7.62),
            (ua['2'][0] - 2.54, ua['2'][1]), ua['2'], color=A)
    uref = ua.ref
    xp, yp = out[0] + 22.86, out[1] + 2.54
    ub = part(sh, 'OPA_FE', 'instrumento:AiP8072', xp, yp, unit=2, ref=uref, refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, 6.0, 'left'))
    sh.wire(out, ub['5'], color=A)
    lab(sh, ub, '6', 'PGA_FB', L=2.54)
    po = ub['7']
    xl = po[0] + 7.62
    sh.wire(po, (xl + 12.7, po[1]), color=A)
    sh.label('PGA_OUT', (xl + 12.7, po[1]), 'R')
    # ladder 499 / 249 / 150 / 100
    t = [(xl, po[1])]
    for k in ('R499', 'R249', 'R150', 'R100'):
        r = two(sh, k, t[-1], 'D')
        t.append(r[2])
    gnd(sh, t[-1])
    for i, nm in enumerate(('T1', 'T2', 'T3')):
        p = t[1 + i]
        sh.wire(p, (p[0] - 7.62, p[1]))
        sh.label(nm, (p[0] - 7.62, p[1]), 'L')
    sh.rect(xb - 12.7, 55.88, xl + 25.4, 104.14, A, 'Buffer x1 y ganancia programable x1 / x2 / x4 / x10')
    sh.text('Ganancia = 1 + Rarriba / Rabajo segun la toma que elija el 4051.', xb - 10.0, 99.0, color=BOX['note'])

    # mux CD74HC4051
    xm, ym = xb + 20.32, 147.32
    m = part(sh, 'HC4051', '74xx:74HC4051', xm, ym, prefix='U', refpos=(3.0, -14.5, 'left'), valpos=(3.0, -12.2, 'left'))
    lab(sh, m, '3', 'PGA_FB', L=7.62)
    # A0 via 1k from PGA_OUT (protects the mux from the +-5 V swing)
    a0 = m['13']
    rp = two(sh, 'R1k', (a0[0] + 2.54, a0[1]), 'R', side='U')
    sh.wire(a0, rp[1])
    labat(sh, rp[2], 'R', 'PGA_OUT', L=2.54)
    for pin, nm in (('14', 'T1'), ('15', 'T2'), ('12', 'T3')):
        lab(sh, m, pin, nm, L=10.16)
    xg = m['1'][0] + 5.08
    for pin in ('1', '5', '2', '4'):
        sh.wire(m[pin], (xg, m[pin][1]))
    sh.wire((xg, m['1'][1]), (xg, m['4'][1] + 2.54))
    gnd(sh, (xg, m['4'][1] + 2.54))
    # selects
    for pin, net in (('11', 'G0'), ('10', 'G1')):
        p = m[pin]
        xs = p[0] - 12.7 - (5.08 if pin == '10' else 0)
        sh.wire(p, (xs - 7.62, p[1]), color=COL['ctl'])
        r = two(sh, 'R10k', (xs, p[1]), 'D', side='L')
        gnd(sh, r[2])
        sh.label(net, (xs - 7.62, p[1]), 'L', 'hier', 'input')
    gl = m['9']
    sh.wire(gl, (gl[0] - 2.54, gl[1]), (gl[0] - 2.54, m['6'][1]))
    sh.wire(m['6'], (gl[0] - 2.54, m['6'][1]))
    sh.wire((gl[0] - 2.54, m['6'][1]), (gl[0] - 2.54, m['6'][1] + 2.54))
    gnd(sh, (gl[0] - 2.54, m['6'][1] + 2.54))
    v = m['16']
    e = stub(sh, v, (0, -1), 5.08)
    pwr(sh, '+3V3A', e)
    sh.wire((v[0], v[1] - 2.54), (v[0] - 7.62, v[1] - 2.54))
    decap(sh, 'C100n', v[0] - 7.62, v[1] - 2.54, side='L')
    pin_gnd(sh, m, '8')
    ve = m['7']
    e = stub(sh, ve, (0, 1), 7.62)
    pwr(sh, '-5VA', e)
    sh.wire((ve[0], ve[1] + 2.54), (ve[0] + 7.62, ve[1] + 2.54))
    decap(sh, 'C100n', ve[0] + 7.62, ve[1] + 2.54)
    sh.rect(xm - 45.72, ym - 25.4, xm + 38.1, ym + 30.48, A, 'Selector de ganancia CD74HC4051')
    sh.text('G1 G0: 00 = x1 (+-20 V)  01 = x2 (+-10 V)\n10 = x4 (+-5 V)  11 = x10 (+-2 V)\n10k a GND: arranca en +-20 V.',
            xm - 43.0, ym + 20.0, color=BOX['note'])

    # level shifter RS8752: Vout = 2*OFFS - PGA_OUT
    xs, ys = xl + 66.04, y + 2.54
    ls = part(sh, 'OPA_LS', 'instrumento:RS8752', xs, ys, unit=1, mirror='x', prefix='U', refpos=(-2.0, -6.0, 'left'),
              valpos=(-2.0, 6.0, 'left'))
    inn, inp, lo = ls['2'], ls['3'], ls['1']
    rin = two(sh, 'R1k', (inn[0] - 12.7, inn[1]), 'R', side='U')
    sh.wire(rin[2], inn, color=A)
    labat(sh, rin[1], 'L', 'PGA_OUT', L=5.08)
    sh.wire(inp, (inp[0] - 17.78, inp[1]))
    sh.label('OFFS', (inp[0] - 17.78, inp[1]), 'L', 'hier', 'input')
    yf = inn[1] - 7.62
    xn = inn[0] - 2.54
    sh.wire((xn, inn[1]), (xn, yf - 7.62))
    rf = two(sh, 'R1k', (xn + 2.54, yf), 'R', side='U')
    cf = two(sh, 'C10p', (xn + 2.54, yf - 7.62), 'R', side='U', dnp=True, value='Cf')
    sh.wire((xn, yf), rf[1]); sh.wire((xn, yf - 7.62), cf[1])
    xo = lo[0] + 2.54
    sh.wire(rf[2], (xo, yf)); sh.wire(cf[2], (xo, yf - 7.62))
    sh.wire((xo, yf - 7.62), (xo, lo[1]))
    sh.wire(lo, (xo + 12.7, lo[1]), color=A)
    sh.label('OUT', (xo + 12.7, lo[1]), 'R', 'hier', 'output')
    sh.rect(xs - 35.56, 55.88, xo + 30.48, 104.14, A, 'Desplazador de nivel: V_ADC = 2 OFFS - V_PGA')
    sh.text('OFFS = 0,5 V: V_PGA +-1 V -> 0..2 V al ADC (invertida).', xs - 33.0, 99.0, color=BOX['note'])

    # spare RS8752 half, power units
    xq, yq = xs, 147.32
    lb = part(sh, 'OPA_LS', 'instrumento:RS8752', xq, yq, unit=2, ref=ls.ref, refpos=(-2.0, -6.0, 'left'), valpos=(-2.0, 6.0, 'left'))
    e = stub(sh, lb['5'], (-1, 0), 5.08)
    sh.wire(e, (e[0], e[1] + 5.08))
    gnd(sh, (e[0], e[1] + 5.08))
    o = lb['7']
    sh.wire(o, (o[0] + 2.54, o[1]), (o[0] + 2.54, o[1] + 7.62), (lb['6'][0] - 2.54, o[1] + 7.62),
            (lb['6'][0] - 2.54, lb['6'][1]), lb['6'])
    power_unit(sh, 'OPA_LS', 'instrumento:RS8752', ls.ref, xq + 30.48, yq, '+3V3A', None)
    power_unit(sh, 'OPA_FE', 'instrumento:AiP8072', uref, xq + 55.88, yq, '+5VA', '-5VA')
    sh.rect(xq - 15.24, yq - 25.4, xq + 76.2, yq + 30.48, BOX['note'], 'Mitad libre y alimentacion de los operacionales')


def power_unit(sh, key, libid, ref, x, y, vp, vn):
    u = part(sh, key, libid, x, y, unit=3, ref=ref, refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.0, 'left'), hide_value=True)
    top, bot = u['8'], u['4']
    e = stub(sh, top, (0, -1), 7.62)
    pwr(sh, vp, e)
    sh.wire((top[0], top[1] - 2.54), (top[0] + 7.62, top[1] - 2.54))
    decap(sh, 'C100n', top[0] + 7.62, top[1] - 2.54)
    if vn is None:
        e = stub(sh, bot, (0, 1), 2.54)
        gnd(sh, e)
    else:
        e = stub(sh, bot, (0, 1), 7.62)
        pwr(sh, vn, e)
        sh.wire((bot[0], bot[1] + 2.54), (bot[0] + 7.62, bot[1] + 2.54))
        decap(sh, 'C100n', bot[0] + 7.62, bot[1] + 2.54)
    return u
