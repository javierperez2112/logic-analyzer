"""Hoja de alimentacion."""
from gen_common import *


def ldo_ap2112(sh, x0, y0, out, title):
    X, Y = x0 + 33.02, y0 + 22.86
    u = part(sh, 'AP2112', 'Regulator_Linear:AP2112K-3.3', X, Y, refpos=(-7.62, -7.0, 'left'), valpos=(-7.62, 9.5, 'left'))
    vin, en, vo = u['1'], u['3'], u['5']
    xi = vin[0] - 12.7
    sh.wire(vin, (xi, vin[1]))
    pwr(sh, '+5V', (vin[0] - 7.62, vin[1]))
    decap(sh, 'C1u', xi, vin[1], side='L')
    sh.wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, vin[1]))
    sh.noconn(u['4'])
    pin_gnd(sh, u, '2')
    xo = vo[0] + 12.7
    sh.wire(vo, (xo, vo[1]))
    pwr(sh, out, (vo[0] + 5.08, vo[1]))
    decap(sh, 'C10u', xo, vo[1])
    sh.rect(x0, y0, x0 + 66.04, y0 + 40.64, BOX['pwr'], title)
    return u


def build(sh):
    # ---------------- input: VBUS -> PTC -> ferrite -> +5V
    x0, y0 = 20.32, 20.32
    y = y0 + 20.32
    pwr(sh, 'VBUS', (x0 + 7.62, y))
    f = two(sh, 'PTC', (x0 + 12.7, y), 'R', side='U')
    sh.wire((x0 + 7.62, y), f[1])
    fb = two(sh, 'FB', (f[2][0] + 5.08, y), 'R', side='U')
    sh.wire(f[2], fb[1])
    xe = fb[2][0] + 17.78
    sh.wire(fb[2], (xe, y))
    pwr(sh, '+5V', (fb[2][0] + 5.08, y))
    flag(sh, (fb[2][0] + 10.16, y))
    decap(sh, 'C10u', xe, y)
    sh.rect(x0, y0, x0 + 73.66, y0 + 40.64, BOX['pwr'], 'Entrada USB 5 V (PTC 0,75 A + ferrite)')
    sh.text('VBUS viene del conector USB-C\n(hoja MCU + USB).', x0 + 2.0, y0 + 33.0, color=BOX['note'])

    ldo_ap2112(sh, 104.14, 20.32, '+3V3', '+3V3 digital (AP2112K-3.3)')
    ldo_ap2112(sh, 180.34, 20.32, '+3V3A', '+3V3A analogico (AP2112K-3.3)')

    # ---------------- +5VA (ferrite)
    x0, y0 = 256.54, 20.32
    y = y0 + 20.32
    pwr(sh, '+5V', (x0 + 10.16, y))
    fb = two(sh, 'FB', (x0 + 15.24, y), 'R', side='U')
    sh.wire((x0 + 10.16, y), fb[1])
    xe = fb[2][0] + 17.78
    sh.wire(fb[2], (xe, y))
    pwr(sh, '+5VA', (fb[2][0] + 5.08, y))
    flag(sh, (fb[2][0] + 10.16, y))
    decap(sh, 'C10u', xe, y)
    sh.rect(x0, y0, x0 + 55.88, y0 + 40.64, BOX['pwr'], '+5VA (ferrite)')

    # ---------------- -5VA: LM2776 inverter + ferrite
    x0, y0 = 20.32, 83.82
    X, Y = x0 + 40.64, y0 + 25.4
    u = part(sh, 'LM2776', 'Regulator_SwitchedCapacitor:LM2776', X, Y, refpos=(3.0, -9.0, 'left'), valpos=(3.0, 13.5, 'left'))
    vin = u['3']
    yv = vin[1] - 5.08
    sh.wire(vin, (vin[0], yv))
    pwr(sh, '+5V', (vin[0], yv))
    sh.wire((vin[0], yv + 2.54), (vin[0] + 7.62, yv + 2.54))
    decap(sh, 'C2u2', vin[0] + 7.62, yv + 2.54)
    en = u['4']
    xe = en[0] - 15.24
    sh.wire(en, (xe, en[1]), (xe, yv + 2.54), (vin[0], yv + 2.54))
    cf = two(sh, 'C1u', (u['5'][0] - 5.08, u['5'][1]), 'D', side='L')
    sh.wire(u['5'], cf[1])
    sh.wire(u['6'], cf[2])
    pin_gnd(sh, u, '2')
    vo = u['1']
    xo = vo[0] + 7.62
    sh.wire(vo, (xo, vo[1]))
    c = two(sh, 'C2u2', (xo, vo[1]), 'D')
    gnd(sh, c[2])
    fb = two(sh, 'FB', (xo + 5.08, vo[1]), 'R', side='U')
    sh.wire((xo, vo[1]), fb[1])
    xm = fb[2][0] + 15.24
    sh.wire(fb[2], (xm, vo[1]))
    c = two(sh, 'C10u', (xm, vo[1]), 'D')
    gnd(sh, c[2])
    sh.wire((fb[2][0] + 5.08, vo[1]), (fb[2][0] + 5.08, vo[1] + 5.08))
    pwr(sh, '-5VA', (fb[2][0] + 5.08, vo[1] + 5.08))
    sh.wire((fb[2][0] + 10.16, vo[1]), (fb[2][0] + 10.16, vo[1] - 2.54))
    flag(sh, (fb[2][0] + 10.16, vo[1] - 2.54))
    sh.rect(x0, y0, x0 + 109.22, y0 + 45.72, BOX['pwr'], '-5VA (LM2776, inversor de carga + ferrite)')
    sh.text('-5VA sin regular: aprox. -(5V - 0,2V) con 25 mA.', x0 + 2.0, y0 + 41.5, color=BOX['note'])

    # ---------------- V+ programmable supply (TLV75801P)
    x0, y0 = 139.7, 83.82
    X, Y = x0 + 25.4, y0 + 22.86
    u = part(sh, 'TLV758', 'Regulator_Linear:TLV75801PDBV', X, Y, refpos=(-7.62, -6.5, 'left'), valpos=(-7.62, 9.5, 'left'))
    vin, en, fbp, vo = u['1'], u['3'], u['4'], u['5']
    xi = vin[0] - 12.7
    sh.wire(vin, (xi, vin[1]))
    pwr(sh, '+5V', (vin[0] - 7.62, vin[1]))
    decap(sh, 'C1u', xi, vin[1], side='L')
    # EN <- VSUP_EN (10k pull-down)
    xen = en[0] - 5.08
    sh.wire(en, (xen, en[1]))
    sh.wire((xen, en[1]), (xen, en[1] + 7.62))
    r = two(sh, 'R10k', (xen, en[1] + 7.62), 'D', side='L')
    gnd(sh, r[2])
    sh.wire((xen, en[1] + 7.62), (xen - 7.62, en[1] + 7.62))
    sh.label('VSUP_EN', (xen - 7.62, en[1] + 7.62), 'L', 'global', 'input')
    pin_gnd(sh, u, '2')
    xo = vo[0] + 12.7
    sh.wire(vo, (xo + 22.86, vo[1]))
    r22 = two(sh, 'R22k', (xo, vo[1]), 'D')
    sh.wire(fbp, r22[2])
    pwr(sh, 'V+', (xo + 7.62, vo[1]))
    decap(sh, 'C1u', xo + 22.86, vo[1])
    # FB node line
    yf = fbp[1]
    xr = [xo + 10.16, xo + 30.48, xo + 58.42]
    sh.wire(r22[2], (xr[2], yf))
    r = two(sh, 'R9k76', (xr[0], yf), 'D')
    gnd(sh, r[2])
    for k, (rk, gate) in enumerate((('R16k9', 'VSUP_S0'), ('R8k06', 'VSUP_S1'))):
        x = xr[1 + k]
        rr = two(sh, rk, (x, yf), 'D')
        q = part(sh, 'Q', 'Transistor_FET:2N7002', x - 2.54, rr[2][1] + 7.62, prefix='Q',
                 refpos=(3.0, -1.0, 'left'), valpos=(3.0, 1.0, 'left'))
        sh.wire(rr[2], q['3'])
        pin_gnd(sh, q, '2')
        g = q['1']
        xg = g[0] - 5.08
        sh.wire(g, (xg, g[1]))
        rp = two(sh, 'R10k', (xg, g[1]), 'D', side='L')
        gnd(sh, rp[2])
        sh.wire((xg, g[1]), (xg - 5.08, g[1]))
        sh.label(gate, (xg - 5.08, g[1]), 'L', 'global', 'input')
    sh.rect(x0, y0, x0 + 165.1, y0 + 66.04, BOX['pwr'], 'Fuente V+ programable (TLV75801P): 1,8 / 2,5 / 3,3 / 4,0 V')
    sh.text('Vout = 0,55 V x (1 + 22k / Rabajo)\nS1 S0 = 00: 9k76 -> 1,80 V   01: 9k76||16k9 -> 2,51 V\n         10: 9k76||8k06 -> 3,29 V   11: las tres -> 4,01 V\nEN y gates con 10k a GND: apagada al arrancar.',
            x0 + 2.0, y0 + 50.0, color=BOX['note'])

    # ---------------- test points + power LED
    x0, y0 = 20.32, 172.72
    rails = ['+5V', '+3V3', '+3V3A', '+5VA', 'DVDD', 'V+']
    for i, n in enumerate(rails):
        x = x0 + 12.7 + i * 17.78
        tp = part(sh, 'TP', 'Connector:TestPoint', x, y0 + 22.86, rot=180, prefix='TP', value=n,
                  refpos=(2.0, 3.0, 'left'), valpos=(2.0, 5.2, 'left'))
        sh.wire(tp['1'], (x, y0 + 17.78))
        pwr(sh, n, (x, y0 + 17.78))
    x = x0 + 12.7 + 6 * 17.78
    tp = part(sh, 'TP', 'Connector:TestPoint', x, y0 + 15.24, prefix='TP', value='-5VA',
              refpos=(2.0, -3.0, 'left'), valpos=(2.0, -5.2, 'left'))
    sh.wire(tp['1'], (x, y0 + 20.32))
    pwr(sh, '-5VA', (x, y0 + 20.32))
    x = x0 + 12.7 + 7 * 17.78
    tp = part(sh, 'TP', 'Connector:TestPoint', x, y0 + 15.24, prefix='TP', value='GND',
              refpos=(2.0, -3.0, 'left'), valpos=(2.0, -5.2, 'left'))
    sh.wire(tp['1'], (x, y0 + 20.32))
    gnd(sh, (x, y0 + 20.32))
    flag(sh, (x + 5.08, y0 + 20.32))
    sh.wire((x, y0 + 20.32), (x + 5.08, y0 + 20.32))
    sh.rect(x0, y0, x0 + 157.48, y0 + 38.1, BOX['pwr'], 'Puntos de prueba (pads)')

    x0 = 190.5
    pwr(sh, '+3V3', (x0 + 12.7, y0 + 10.16))
    r = two(sh, 'R1k', (x0 + 12.7, y0 + 10.16), 'D')
    d = part(sh, 'LED', 'Device:LED_Small', x0 + 12.7, r[2][1] + 2.54, rot=90, prefix='D', value='LED encendido',
             refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.0, 'left'))
    sh.wire(r[2], d['2'])
    gnd(sh, d['1'])
    sh.rect(x0, y0, x0 + 45.72, y0 + 38.1, BOX['pwr'], 'LED de encendido')
