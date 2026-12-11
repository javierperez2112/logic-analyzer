"""Hoja del analizador logico: conector, ESD, 220R, 74LVC8T245 x2, VIO."""
from gen_common import *


def rn(sh, key, x, y, lefts, rights, lkind='local', rkind='local', rcol=None, lcol=None, rshape='bidirectional'):
    """R_Pack04 rotated 90 (series). lefts/rights: 4 net names top->bottom (None = skip)."""
    r = part(sh, key, 'Device:R_Pack04', x, y, rot=90, prefix='RN', refpos=(0, -5.6, None), valpos=(0, 8.4, None))
    lp = ['5', '6', '7', '8']
    rp = ['4', '3', '2', '1']
    for i in range(4):
        if lefts[i]:
            lab(sh, r, lp[i], lefts[i], L=5.08, kind=lkind, color=lcol)
        if rights[i] == 'GND':
            continue
        if rights[i]:
            lab(sh, r, rp[i], rights[i], L=5.08, kind=rkind, shape=rshape, color=rcol)
    if rights[0] == 'GND':
        xs = r['4'][0] + 2.54
        for p in rp:
            sh.wire(r[p], (xs, r[p][1]))
        sh.wire((xs, r['4'][1]), (xs, r['1'][1] + 2.54))
        gnd(sh, (xs, r['1'][1] + 2.54))
    return r


def bank(sh, x0, y0, n0, suffix, dirnet, oenet):
    names = list(range(n0, n0 + 8))
    J = ['LA%d_J' % n for n in names]
    A = ['LA%d_A' % n for n in names]
    B = ['LA%d_B' % n for n in names]
    G = ['LA%d' % n for n in names]
    xa, xp, xu, xb = x0 + 20.32, x0 + 50.8, x0 + 106.68, x0 + 152.4
    for k in range(2):
        y = y0 + 15.24 + k * 17.78
        ra = rn(sh, 'RN220', xa, y, J[4 * k:4 * k + 4], [None] * 4, lcol=COL['la'])
        rp_ = rn(sh, 'RN100k', xp, y, [None] * 4, ['GND'] * 4)
        for i, (pa, pp) in enumerate(zip(('4', '3', '2', '1'), ('5', '6', '7', '8'))):
            sh.wire(ra[pa], rp_[pp], color=COL['la'])
            mx = round((ra[pa][0] + rp_[pp][0]) / 2 / 1.27) * 1.27
            sh.label(A[4 * k + i], (mx, ra[pa][1]), 'R')
        rn(sh, 'RN220', xb, y, B[4 * k:4 * k + 4], G[4 * k:4 * k + 4], rkind='global', lcol=COL['la'], rcol=COL['la'])
    u = part(sh, 'LVC8T245', 'Logic_LevelTranslator:SN74LVC8T245', xu, y0 + 33.02, refpos=(3.0, 30.5, 'left'),
             valpos=(3.0, 32.8, 'left'))
    for i in range(8):
        lab(sh, u, str(3 + i), A[i], L=5.08, color=COL['la'])
        lab(sh, u, str(21 - i), B[i], L=5.08, color=COL['la'])
    # DIR, OE with 10k pull-ups to VIO
    # OE#: pull-up straight up, left of the A-side labels
    p = u['22']
    sh.wire(p, (p[0] - 35.56, p[1]), color=COL['ctl'])
    r = two(sh, 'R10k', (p[0] - 27.94, p[1]), 'U', side='R')
    pwr(sh, 'VIO', r[2])
    sh.label(oenet, (p[0] - 35.56, p[1]), 'L', 'global', 'input')
    # DIR: dropped below the IC so its pull-up does not cross OE#
    p = u['2']
    yd = p[1] + 10.16
    sh.wire(p, (p[0] - 7.62, p[1]), (p[0] - 7.62, yd), (p[0] - 27.94, yd), color=COL['ctl'])
    r = two(sh, 'R10k', (p[0] - 15.24, yd), 'U', side='R')
    pwr(sh, 'VIO', r[2])
    sh.label(dirnet, (p[0] - 27.94, yd), 'L', 'global', 'input')
    # supplies
    va, vb = u['1'], u['23']
    e = stub(sh, va, (0, -1), 7.62)
    pwr(sh, 'VIO', e)
    sh.wire((va[0], va[1] - 2.54), (va[0] - 7.62, va[1] - 2.54))
    decap(sh, 'C100n', va[0] - 7.62, va[1] - 2.54, side='L')
    e = stub(sh, vb, (0, -1), 7.62)
    pwr(sh, '+3V3', e)
    sh.wire((vb[0], vb[1] - 2.54), (vb[0] + 7.62, vb[1] - 2.54))
    decap(sh, 'C100n', vb[0] + 7.62, vb[1] - 2.54)
    pin_gnd(sh, u, '11')
    sh.rect(x0, y0 - 12.7, x0 + 177.8, y0 + 71.12, BOX['la'],
            'Canales %d-%d: 220R -> 74LVC8T245 (A = VIO, B = 3V3) -> 220R -> GPIO' % (n0, n0 + 7))


def build(sh):
    # connector
    X, Y = 58.42, 55.88
    j = part(sh, 'H2x12', 'Connector_Generic:Conn_02x12_Odd_Even', X, Y, prefix='J', value='J_LA 2x12',
             refpos=(1.27, -16.5, None), valpos=(1.27, 19.0, None))
    pinnet = {}
    for i in range(8):
        pinnet[str(1 + i)] = 'LA%d_J' % i
        pinnet[str(11 + i)] = 'LA%d_J' % (8 + i)
    for p in ('9', '10', '19', '20', '24'):
        pinnet[p] = 'GND'
    for p, net in pinnet.items():
        if net == 'GND':
            e = stub(sh, j[p], j.out(p), 5.08 if p == '24' else 22.86)
            gnd(sh, e)
        else:
            lab(sh, j, p, net, L=5.08, color=COL['la'])
    lab(sh, j, '21', 'VREF', L=5.08, kind='global')
    e = stub(sh, j['22'], j.out('22'), 33.02)
    pwr(sh, 'V+', e)
    e = stub(sh, j['23'], j.out('23'), 30.48)
    pwr(sh, '+5V', e)
    sh.rect(X - 40.64, Y - 33.02, X + 43.18, Y + 33.02, BOX['la'], 'Conector J_LA (2x12, 2,54 mm)')
    sh.text('1-8: LA0-LA7   11-18: LA8-LA15\n9, 10, 19, 20, 24: GND\n21: VREF   22: V+   23: +5V', X - 38.0, Y + 24.0, color=BOX['note'])

    # ESD
    esd_nets = [['LA%d_J' % (4 * k + i) for i in range(4)] for k in range(4)] + [['VREF', 'V+', None, None]]
    for k, nets in enumerate(esd_nets):
        x = 132.08 + k * 55.88
        u = part(sh, 'TPD4E', 'Power_Protection:TPD4E05U06DQA', x, 40.64, refpos=(-12.7, -10.5, 'left'), valpos=(-3.0, -10.5, 'left'))
        for pin, net in zip(('1', '2', '4', '5'), nets):
            if net is None:
                sh.noconn(u[pin])
            elif net == 'V+':
                e = stub(sh, u[pin], u.out(pin), 7.62)
                sh.wire(e, (e[0], e[1] - 2.54))
                pwr(sh, 'V+', (e[0], e[1] - 2.54))
            elif net == 'VREF':
                lab(sh, u, pin, net, L=5.08, kind='global')
            else:
                lab(sh, u, pin, net, L=5.08, color=COL['la'])
        for pin in ('6', '7', '9', '10'):
            sh.noconn(u[pin])
        e = stub(sh, u['3'], (0, 1), 2.54)
        gnd(sh, e)
    sh.rect(106.68, 20.32, 106.68 + 5 * 55.88 - 2.54, 58.42, BOX['la'],
            'ESD TPD4E05U06 (junto al conector)')

    bank(sh, 106.68, 81.28, 0, 'L', 'LA_DIR_L', '~{LA_OE_L}')
    bank(sh, 106.68, 167.64, 8, 'H', 'LA_DIR_H', '~{LA_OE_H}')

    # VIO selection
    x0, y0 = 17.78, 104.14
    jp = part(sh, 'H3', 'Jumper:Jumper_3_Bridged12', x0 + 25.4, y0 + 20.32, prefix='JP', value='VIO (1-2: 3V3)',
              refpos=(0, -3.0, None), valpos=(0, -5.2, None))
    e = stub(sh, jp['1'], (-1, 0), 10.16)
    sh.wire(e, (e[0], e[1] - 2.54))
    pwr(sh, '+3V3', (e[0], e[1] - 2.54))
    lab(sh, jp, '3', 'VREF', L=5.08, kind='global')
    c = jp['2']
    e = stub(sh, c, (0, 1), 5.08)
    sh.wire(e, (c[0] + 15.24, e[1]))
    r = two(sh, 'R100k', (c[0] + 15.24, e[1]), 'D')
    gnd(sh, r[2])
    sh.wire(e, (c[0] - 7.62, e[1]))
    sh.wire((c[0] - 7.62, e[1]), (c[0] - 7.62, e[1] - 2.54))
    pwr(sh, 'VIO', (c[0] - 7.62, e[1] - 2.54))
    flag(sh, (c[0] + 7.62, e[1]))
    sh.rect(x0, y0 - 10.16, x0 + 63.5, y0 + 43.18, BOX['la'], 'Tensión de E/S (VIO)')
    sh.text('1-2: 3V3 (por defecto)\n2-3: VREF del conector\n100k: VIO en 0 si queda abierto', x0 + 2.0, y0 + 34.0, color=BOX['note'])
