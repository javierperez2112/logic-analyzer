"""Hoja: generador (MS9708 + LMH6643 diferencial + BNC W1 + header de autocalibracion)."""
from gen_common import *
from sheet_ch import power_unit

D = COL['dac']
A = COL['ana']


def build(sh):
    # ---- DAC ------------------------------------------------------------------
    x, y = 91.44, 106.68
    u = part(sh, 'DAC', 'instrumento:MS9708', x, y, prefix='U', refpos=(-12.7, -25.0, 'left'), valpos=(-12.7, 25.0, 'left'))
    for b in range(8):
        labat(sh, u[u.by_name('DB%d' % b)[0]], 'L', 'DAC_DB%d' % b, L=5.08, kind='global', shape='input', color=D)
    labat(sh, u['28'], 'L', 'DAC_CLK', L=5.08, kind='global', shape='input', color=COL['clk'])
    sl = u['15']
    xr = sl[0] - 22.86
    sh.wire(sl, (xr - 7.62, sl[1]), color=COL['ctl'])
    r = two(sh, 'R10k', (xr, sl[1]), 'U', side='L')
    pwr(sh, '+3V3A', r[2])
    sh.label('DAC_SLEEP', (xr - 7.62, sl[1]), 'L', 'global', 'input')
    # supplies
    av, dv = u['24'], u['27']
    e = stub(sh, av, (0, -1), 5.08)
    sh.wire(e, (e[0] - 17.78, e[1]))
    pwr(sh, '+3V3A', (e[0] - 2.54, e[1]))
    decap(sh, 'C100n', e[0] - 10.16, e[1], side='L')
    decap(sh, 'C10u', e[0] - 17.78, e[1], side='L')
    e = stub(sh, dv, (0, -1), 5.08)
    sh.wire(e, (e[0] + 7.62, e[1]))
    pwr(sh, '+3V3', (e[0] + 2.54, e[1]))
    decap(sh, 'C100n', e[0] + 7.62, e[1])
    # bottom: ACOM, DCOM, NC -> GND bus
    bot = [u[p] for p in ('20', '26', '9', '10', '11', '12', '13', '14', '25')]
    yb = bot[0][1] + 2.54
    for p in bot:
        sh.wire(p, (p[0], yb))
    sh.wire((bot[0][0], yb), (bot[-1][0], yb))
    gnd(sh, (bot[0][0], yb))
    # right side
    ia, ib = u['22'], u['21']
    sh.wire(ia, (ia[0] + 30.48, ia[1]), color=D)
    sh.label('IOUTA', (ia[0] + 30.48, ia[1]), 'R')
    decap(sh, 'R49R9', ia[0] + 25.4, ia[1])
    sh.wire(ib, (ib[0] + 10.16, ib[1]), color=D)
    sh.label('IOUTB', (ib[0] + 10.16, ib[1]), 'R')
    decap(sh, 'R49R9', ib[0] + 5.08, ib[1], side='L')
    p = u['17']   # REFIO
    sh.wire(p, (p[0] + 20.32, p[1]))
    decap(sh, 'C100n', p[0] + 20.32, p[1])
    p = u['18']   # FSADJ
    sh.wire(p, (p[0] + 12.7, p[1]))
    decap(sh, 'R1k91', p[0] + 12.7, p[1])
    p = u['19']   # COMP1 -> 100 nF to AVDD
    sh.wire(p, (p[0] + 5.08, p[1]))
    c = two(sh, 'C100n', (p[0] + 5.08, p[1]), 'D', side='L')
    sh.wire(c[2], (c[2][0] + 2.54, c[2][1]))
    pwr(sh, '+3V3A', (c[2][0] + 2.54, c[2][1]))
    p = u['23']   # COMP2
    sh.wire(p, (p[0] + 15.24, p[1]))
    decap(sh, 'C100n', p[0] + 15.24, p[1])
    pin_gnd(sh, u, '16')  # REFLO
    sh.rect(40.64, 66.04, 139.7, 147.32, BOX['dac'], 'DAC del generador - MS9708, 8 bit')
    sh.text('FSADJ 1,91k: fondo de escala 20 mA.\nSLEEP con 10k a 3V3A: arranca apagado.\nNC (9-14, 25) a GND segun hoja de datos.',
            43.18, 134.62, color=BOX['note'])

    # ---- differential amplifier ---------------------------------------------
    xa, ya = 195.58, 101.6
    oa = part(sh, 'OPA_GEN', 'instrumento:LMH6643', xa, ya, unit=1, mirror='x', prefix='U',
              refpos=(-2.0, 6.5, 'left'), valpos=(-2.0, 8.7, 'left'))
    nm, pp, out = oa['2'], oa['3'], oa['1']
    # (-) leg: IOUTB -> 1k -> node, feedback 4k53 || 3p3 to the output
    xn = nm[0] - 5.08
    ri = two(sh, 'R1k', (xn - 5.08, nm[1]), 'R', side='D')
    sh.wire(ri[2], nm, color=A)
    labat(sh, ri[1], 'L', 'IOUTB', L=5.08)
    xo = out[0] + 5.08
    yf1, yf2 = nm[1] - 7.62, nm[1] - 15.24
    sh.wire((xn, nm[1]), (xn, yf2))
    rf = two(sh, 'R4k53', (xn + 5.08, yf1), 'R', side='U')
    cf = two(sh, 'C3p3', (xn + 5.08, yf2), 'R', side='U')
    sh.wire((xn, yf1), rf[1]); sh.wire((xn, yf2), cf[1])
    sh.wire(rf[2], (xo, yf1)); sh.wire(cf[2], (xo, yf2))
    sh.wire((xo, yf2), (xo, out[1]))
    # (+) leg: IOUTA -> 1k -> node, 4k53 || 3p3 to GND
    rp = two(sh, 'R1k', (xn - 15.24, pp[1]), 'R', side='D')
    labat(sh, rp[1], 'L', 'IOUTA', L=5.08)
    sh.wire(rp[2], pp, color=A)
    decap(sh, 'R4k53', xn - 5.08, pp[1], side='L')
    decap(sh, 'C3p3', xn, pp[1], side='R')
    # output -> 49R9 -> W1
    r = two(sh, 'R49R9', (xo + 5.08, out[1]), 'R', side='U')
    sh.wire(out, r[1], color=A)
    xw = r[2][0] + 12.7
    sh.wire(r[2], (xw + 12.7, out[1]), color=A)
    d = part(sh, 'BAV199', 'instrumento:BAV199', xw + 5.08, out[1], prefix='D', refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.2, 'left'))
    e = stub(sh, d['2'], (0, -1), 2.54)
    pwr(sh, '+5VA', e)
    e = stub(sh, d['1'], (0, 1), 2.54)
    pwr(sh, '-5VA', e)
    j = part(sh, 'BNC', 'Connector:Conn_Coaxial', xw + 20.32 + 5.08, out[1], prefix='J', value='W1 (BNC)',
             refpos=(2.0, -4.5, 'left'), valpos=(2.0, -2.3, 'left'))
    pin_gnd(sh, j, '2')
    # autocal header: 1 CH1, 2 W1, 3 CH2
    h = part(sh, 'H3', 'Connector_Generic:Conn_01x03', xw + 2.54, out[1] + 22.86, prefix='J', value='Autocal',
             refpos=(2.0, -5.5, 'left'), valpos=(2.0, 5.5, 'left'))
    p2 = h['2']
    xh = p2[0] - 5.08
    sh.wire((xh, out[1]), (xh, p2[1]), p2, color=A)
    labat(sh, h['1'], 'L', 'CH1_IN', L=12.7, kind='global', shape='bidirectional', color=A)
    labat(sh, h['3'], 'L', 'CH2_IN', L=12.7, kind='global', shape='bidirectional', color=A)
    sh.rect(162.56, 71.12, xw + 40.64, 139.7, BOX['dac'], 'Amplificador diferencial y salida W1 (+-4,5 V, 50 Ohm)')
    sh.text('Vout = 4,53k / 1k x (V_IOUTA - V_IOUTB): +-4,53 V en vacio.\n'
            'Autocal: jumper entre 1-2 lleva W1 a CH1; entre 2-3, a CH2.', 165.1, 127.0, color=BOX['note'])

    # ---- spare half + power ----------------------------------------------------
    xq, yq = 195.58, 172.72
    ob = part(sh, 'OPA_GEN', 'instrumento:LMH6643', xq, yq, unit=2, ref=oa.ref, refpos=(-2.0, -6.0, 'left'),
              valpos=(-2.0, 6.0, 'left'))
    e = stub(sh, ob['5'], (-1, 0), 5.08)
    sh.wire(e, (e[0], e[1] + 5.08))
    gnd(sh, (e[0], e[1] + 5.08))
    o = ob['7']
    sh.wire(o, (o[0] + 2.54, o[1]), (o[0] + 2.54, o[1] + 7.62), (ob['6'][0] - 2.54, o[1] + 7.62),
            (ob['6'][0] - 2.54, ob['6'][1]), ob['6'])
    power_unit(sh, 'OPA_GEN', 'instrumento:LMH6643', oa.ref, xq + 30.48, yq, '+5VA', '-5VA')
    sh.rect(162.56, 152.4, xq + 50.8, 200.66, BOX['note'], 'Mitad libre y alimentacion del LMH6643')
