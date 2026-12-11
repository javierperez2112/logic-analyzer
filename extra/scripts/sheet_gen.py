"""Hoja: generador (MS9708 + LMH6643 diferencial + BNC W1 + header de autocalibracion)."""
from gen_common import *
from sheet_ch import power_unit

D = COL['dac']
A = COL['ana']


def build(sh):
    # ---- DAC ------------------------------------------------------------------
    x, y = 106.68, 101.6
    u = part(sh, 'DAC', 'instrumento:MS9708', x, y, prefix='U', refpos=(-15.24, 28.5, 'left'), valpos=(-15.24, 30.8, 'left'))
    for b in range(8):
        labat(sh, u[u.by_name('DB%d' % b)[0]], 'L', 'DAC_DB%d' % b, L=5.08, kind='global', shape='input', color=D)
    labat(sh, u['28'], 'L', 'DAC_CLK', L=5.08, kind='global', shape='input', color=COL['clk'])
    sl = u['15']
    xr = sl[0] - 22.86
    sh.wire(sl, (xr - 7.62, sl[1]), color=COL['ctl'])
    r = two(sh, 'R10k', (xr, sl[1]), 'U', side='R')
    pwr(sh, '+3V3A', r[2])
    sh.label('DAC_SLEEP', (xr - 7.62, sl[1]), 'L', 'global', 'input')
    # supplies
    av, dv = u['24'], u['27']
    e = stub(sh, av, (0, -1), 10.16)
    sh.wire(e, (e[0] - 20.32, e[1]))
    pwr(sh, '+3V3A', (e[0] - 5.08, e[1]))
    decap(sh, 'C100n', e[0] - 10.16, e[1], side='L')
    decap(sh, 'C10u', e[0] - 20.32, e[1], side='L')
    e = stub(sh, dv, (0, -1), 10.16)
    sh.wire(e, (e[0] + 10.16, e[1]))
    pwr(sh, '+3V3', e)
    decap(sh, 'C100n', e[0] + 10.16, e[1])
    # bottom: ACOM, DCOM, REFLO, NC -> GND bus
    bot = [u[p] for p in ('20', '26', '16', '9', '10', '11', '12', '13', '14', '25')]
    yb = bot[0][1] + 2.54
    for p in bot:
        sh.wire(p, (p[0], yb))
    sh.wire((bot[0][0], yb), (bot[-1][0], yb))
    gnd(sh, (bot[-1][0], yb))
    # right side
    ia, ib = u['22'], u['21']
    sh.wire(ia, (ia[0] + 27.94, ia[1]), color=D)
    sh.label('IOUTA', (ia[0] + 27.94, ia[1]), 'R')
    decap(sh, 'R49R9', ia[0] + 22.86, ia[1])
    sh.wire(ib, (ib[0] + 10.16, ib[1]), color=D)
    sh.label('IOUTB', (ib[0] + 10.16, ib[1]), 'R')
    decap(sh, 'R49R9', ib[0] + 5.08, ib[1], side='L')
    p = u['17']   # REFIO
    sh.wire(p, (p[0] + 27.94, p[1]))
    decap(sh, 'C100n', p[0] + 27.94, p[1])
    p = u['18']   # FSADJ
    sh.wire(p, (p[0] + 5.08, p[1]))
    decap(sh, 'R1k91', p[0] + 5.08, p[1], side='R')
    p = u['19']   # COMP1 -> 100 nF to AVDD
    sh.wire(p, (p[0] + 15.24, p[1]))
    c = two(sh, 'C100n', (p[0] + 15.24, p[1]), 'U', side='R')
    pwr(sh, '+3V3A', c[2])
    p = u['23']   # COMP2
    sh.wire(p, (p[0] + 12.7, p[1]))
    decap(sh, 'C100n', p[0] + 12.7, p[1])
    sh.rect(33.02, 55.88, 162.56, 152.4, BOX['dac'], 'DAC del generador - MS9708, 8 bit')
    sh.text('FSADJ 1,91k: fondo de escala 20 mA.  IOUTA/IOUTB con 49R9 a GND.\n'
            'SLEEP con 10k a 3V3A: arranca apagado.  NC (9-14, 25) a GND.', 35.56, 143.0, color=BOX['note'])

    # ---- differential amplifier ---------------------------------------------
    xa, ya = 210.82, 96.52
    oa = part(sh, 'OPA_GEN', 'instrumento:LMH6643', xa, ya, unit=1, mirror='x', prefix='U',
              refpos=(-2.0, 6.5, 'left'), valpos=(-2.0, 8.8, 'left'))
    nm, pp, out = oa['2'], oa['3'], oa['1']
    xn = nm[0] - 5.08
    # (-) leg: IOUTB -> 1k -> node, 4k53 || 3p3 to the output
    ri = two(sh, 'R1k', (xn - 10.16, nm[1]), 'R', side='U')
    sh.wire(ri[2], nm, color=A)
    labat(sh, ri[1], 'L', 'IOUTB', L=5.08)
    xo = out[0] + 5.08
    yf1, yf2 = nm[1] - 7.62, nm[1] - 15.24
    sh.wire((xn, nm[1]), (xn, yf2))
    rf = two(sh, 'R4k53', (xn + 7.62, yf1), 'R', side='U')
    cf = two(sh, 'C3p3', (xn + 7.62, yf2), 'R', side='U')
    sh.wire((xn, yf1), rf[1]); sh.wire((xn, yf2), cf[1])
    sh.wire(rf[2], (xo, yf1)); sh.wire(cf[2], (xo, yf2))
    sh.wire((xo, yf2), (xo, out[1]))
    # (+) leg: IOUTA -> 1k -> node, 4k53 || 3p3 to GND
    rp = two(sh, 'R1k', (xn - 25.4, pp[1]), 'R', side='D')
    labat(sh, rp[1], 'L', 'IOUTA', L=5.08)
    sh.wire(rp[2], pp, color=A)
    decap(sh, 'R4k53', xn - 10.16, pp[1], side='L')
    decap(sh, 'C3p3', xn - 2.54, pp[1], side='R')
    # output -> 49R9 -> W1 node -> BNC, clamp, autocal header
    r = two(sh, 'R49R9P', (xo + 5.08, out[1]), 'R', side='U')
    sh.wire(out, r[1], color=A)
    xh = r[2][0] + 7.62
    xw = xh + 10.16
    d = part(sh, 'BAV199', 'instrumento:BAV199', xw + 5.08, out[1], prefix='D', refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.2, 'left'))
    pwr(sh, '+5VA', stub(sh, d['2'], (0, -1), 2.54))
    pwr(sh, '-5VA', stub(sh, d['1'], (0, 1), 2.54))
    j = part(sh, 'BNC', 'Connector:Conn_Coaxial', xw + 25.4, out[1], prefix='J', value='W1 (BNC)',
             refpos=(2.0, -4.5, 'left'), valpos=(2.0, -2.3, 'left'))
    pin_gnd(sh, j, '2')
    sh.wire(r[2], j['1'], color=A)
    h = part(sh, 'H3', 'Connector_Generic:Conn_01x03', xh, out[1] + 20.32, rot=90, prefix='J', value='Autocal',
             refpos=(0, 4.5, None), valpos=(0, 6.8, None))
    sh.wire((xh, out[1]), h['2'], color=A)
    # pin 1 = CH1, pin 3 = CH2 (wired to whichever side each pin ends up on)
    for pin, net in (('1', 'CH1_IN'), ('3', 'CH2_IN')):
        p = h[pin]
        dx = 7.62 if p[0] > xh else -7.62
        sh.wire(p, (p[0], p[1] - 2.54), (p[0] + dx, p[1] - 2.54), color=A)
        sh.label(net, (p[0] + dx, p[1] - 2.54), 'R' if dx > 0 else 'L', 'global', 'bidirectional')
    sh.rect(167.64, 66.04, xw + 43.18, 139.7, BOX['dac'], 'Amplificador diferencial y salida W1 (+-4,5 V, 50 Ohm)')
    sh.text('Vout = 4,53k / 1k x (V_IOUTA - V_IOUTB): +-4,53 V en vacío.\n'
            'Autocal: jumper 1-2 lleva W1 a CH1; jumper 2-3, a CH2.', 167.64, 130.81, color=BOX['note'])

    # ---- spare half + power ----------------------------------------------------
    xq, yq = 185.42, 172.72
    ob = part(sh, 'OPA_GEN', 'instrumento:LMH6643', xq, yq, unit=2, ref=oa.ref, refpos=(-2.0, -6.0, 'left'),
              valpos=(-2.0, -8.3, 'left'))
    e = stub(sh, ob['5'], (-1, 0), 5.08)
    sh.wire(e, (e[0], e[1] + 5.08))
    gnd(sh, (e[0], e[1] + 5.08))
    o = ob['7']
    sh.wire(o, (o[0] + 2.54, o[1]), (o[0] + 2.54, o[1] + 7.62), (ob['6'][0] - 2.54, o[1] + 7.62),
            (ob['6'][0] - 2.54, ob['6'][1]), ob['6'])
    power_unit(sh, 'OPA_GEN', 'instrumento:LMH6643', oa.ref, xq + 33.02, yq, '+5VA', '-5VA')
    sh.rect(167.64, 147.32, xq + 55.88, 198.12, BOX['note'], 'Mitad libre y alimentación del LMH6643')
