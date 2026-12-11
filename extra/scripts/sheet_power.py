"""Hoja de alimentacion."""
from gen_common import *


def ldo_ap2112(sh, x0, y0, out, title):
    X, Y = x0 + 30.48, y0 + 20.32
    u = part(sh, 'AP2112', 'Regulator_Linear:AP2112K-3.3', X, Y, refpos=(-7.62, -6.0, 'left'), valpos=(-7.62, 9.0, 'left'))
    vin, en, vo = u['1'], u['3'], u['5']
    xi = vin[0] - 12.7
    sh.wire(vin, (xi, vin[1]))
    pwr(sh, '+5V', (vin[0] - 5.08, vin[1]))
    decap(sh, 'C1u', xi, vin[1], side='L')
    sh.wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, vin[1]))
    sh.noconn(u['4'])
    pin_gnd(sh, u, '2')
    xo = vo[0] + 12.7
    sh.wire(vo, (xo, vo[1]))
    pwr(sh, out, (vo[0] + 5.08, vo[1]))
    decap(sh, 'C10u', xo, vo[1])
    sh.rect(x0, y0, x0 + 63.5, y0 + 38.1, BOX['pwr'], title)
    return u


def ferrite_rail(sh, x0, y0, w, src, dst, title, ptc=False):
    y = y0 + 17.78
    x = x0 + 7.62
    pwr(sh, src, (x, y))
    if ptc:
        f = two(sh, 'PTC', (x + 5.08, y), 'R', side='U')
        sh.wire((x, y), f[1])
        x = f[2][0] + 7.62
        sh.wire(f[2], (x, y))
    fb = two(sh, 'FB2A' if ptc else 'FB', (x + 5.08, y), 'R', kind='FB', side='D')
    sh.wire((x, y), fb[1])
    xe = fb[2][0] + 25.4
    sh.wire(fb[2], (xe, y))
    pwr(sh, dst, (fb[2][0] + 5.08, y))
    flag(sh, (fb[2][0] + 15.24, y))
    decap(sh, 'C10u', xe, y)
    sh.rect(x0, y0, x0 + w, y0 + 38.1, BOX['pwr'], title)


def build(sh):
    # ---------------- row 1: input, +3V3, +3V3A, +5VA
    ferrite_rail(sh, 20.32, 20.32, 76.2, 'VBUS', '+5V', 'Entrada USB 5 V (PTC 0,75 A + ferrite)', ptc=True)
    sh.text('VBUS viene del USB-C (hoja MCU y USB).', 22.86, 52.0, color=BOX['note'])
    ldo_ap2112(sh, 101.6, 20.32, '+3V3', '+3V3 digital (AP2112K-3.3)')
    ldo_ap2112(sh, 170.18, 20.32, '+3V3A', '+3V3A analógico (AP2112K-3.3)')
    ferrite_rail(sh, 238.76, 20.32, 55.88, '+5V', '+5VA', '+5VA (ferrite desde +5V)')

    # ---------------- row 2: -5VA (LM2776 + ferrite)
    x0, y0 = 20.32, 63.5
    X, Y = x0 + 30.48, y0 + 30.48
    u = part(sh, 'LM2776', 'Regulator_SwitchedCapacitor:LM2776', X, Y, refpos=(-10.16, 12.0, 'left'), valpos=(-10.16, 14.3, 'left'))
    vin = u['3']
    yv = vin[1] - 10.16
    en = u['4']
    sh.wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, yv), (vin[0] + 7.62, yv))
    sh.wire(vin, (vin[0], yv))
    pwr(sh, '+5V', (vin[0] - 5.08, yv))
    decap(sh, 'C2u2', vin[0] + 7.62, yv)
    cf = two(sh, 'C1u', (u['5'][0] - 5.08, u['5'][1]), 'D', side='L')
    sh.wire(u['5'], cf[1])
    sh.wire(u['6'], cf[2])
    pin_gnd(sh, u, '2')
    vo = u['1']
    xo = vo[0] + 7.62
    sh.wire(vo, (xo, vo[1]))
    decap(sh, 'C2u2', xo, vo[1], side='L')
    fb = two(sh, 'FB', (xo + 5.08, vo[1]), 'R', side='U')
    sh.wire((xo, vo[1]), fb[1])
    xm = fb[2][0] + 22.86
    sh.wire(fb[2], (xm, vo[1]))
    sh.wire((fb[2][0] + 5.08, vo[1]), (fb[2][0] + 5.08, vo[1] + 5.08))
    pwr(sh, '-5VA', (fb[2][0] + 5.08, vo[1] + 5.08))
    flag(sh, (fb[2][0] + 12.7, vo[1]))
    decap(sh, 'C10u', xm, vo[1])
    sh.rect(x0, y0, x0 + 101.6, y0 + 55.88, BOX['pwr'], '-5VA (LM2776, inversor de carga + ferrite)')
    sh.text('-5VA sin regular: aprox. -(5 V - 0,2 V) con 25 mA.', x0 + 2.0, y0 + 51.0, color=BOX['note'])

    # ---------------- row 2: V+ programmable supply (TLV75801P) + INA226
    x0, y0 = 127.0, 63.5
    X, Y = x0 + 43.18, y0 + 30.48
    u = part(sh, 'TLV758', 'Regulator_Linear:TLV75801PDBV', X, Y, refpos=(-7.62, -6.0, 'left'), valpos=(-7.62, 9.0, 'left'))
    vin, en, fbp, vo = u['1'], u['3'], u['4'], u['5']
    xi = vin[0] - 12.7
    sh.wire(vin, (xi, vin[1]))
    pwr(sh, '+5V', (vin[0] - 5.08, vin[1]))
    decap(sh, 'C1u', xi, vin[1], side='L')
    # EN node (VSUP_EN_RD): VSUP_EN by 10k, 100k to GND, INA226 ALERT and XL9535 P17
    xen = en[0] - 2.54
    ye = en[1] + 10.16
    ye2 = ye + 7.62
    sh.wire(en, (xen, en[1]), (xen, ye2), color=COL['ctl'])
    sh.wire((xen, ye), (xen - 5.08, ye), color=COL['ctl'])
    r = two(sh, 'R10k', (xen - 5.08, ye), 'L', side='D')
    sh.wire(r[2], (r[2][0] - 5.08, ye), color=COL['ctl'])
    sh.label('VSUP_EN', (r[2][0] - 5.08, ye), 'L', 'global', 'input')
    decap(sh, 'R100k', xen, ye2, side='R')
    sh.wire((xen, ye2), (xen - 7.62, ye2), color=COL['ctl'])
    sh.label('VSUP_EN_RD', (xen - 7.62, ye2), 'L', 'global', 'bidirectional')
    pin_gnd(sh, u, '2')
    # OUT -> C1u -> shunt 0R2 -> V+ (FB divider taken after the shunt)
    yu = vo[1] - 7.62
    xk = vo[0] + 2.54
    xc = xk + 5.08
    xs = xk + 10.16
    sh.wire(vo, (xk, vo[1]), (xk, yu), (xs, yu))
    decap(sh, 'C1u', xc, yu)
    sh.label('V_LDO', (xk, yu), 'R')
    rs = two(sh, 'R0R2', (xs, yu), 'R', side='U')
    xo = rs[2][0] + 5.08
    sh.wire(rs[2], (xo + 27.94, yu))
    r22 = two(sh, 'R22k', (xo, yu), 'D', side='L')
    yf = fbp[1]
    sh.wire(r22[2], (xo, yf))
    r = two(sh, 'R9k76', (xo, yf), 'D', side='L')
    gnd(sh, r[2])
    pwr(sh, 'V+', (xo + 15.24, yu))
    flag(sh, (xo + 22.86, yu))
    decap(sh, 'C1u', xo + 27.94, yu)
    sh.wire(fbp, (xo, yf))
    xr = [xo, xo + 38.1, xo + 86.36]
    sh.wire((xo, yf), (xr[2], yf))
    for k, (rk, gate) in enumerate((('R16k9', 'VSUP_S0'), ('R8k06', 'VSUP_S1'))):
        x = xr[1 + k]
        rr = two(sh, rk, (x, yf), 'D')
        q = part(sh, 'Q', 'Transistor_FET:2N7002', x - 2.54, rr[2][1] + 7.62, prefix='Q',
                 refpos=(5.5, -1.0, 'left'), valpos=(5.5, 1.2, 'left'))
        sh.wire(rr[2], q['3'])
        pin_gnd(sh, q, '2')
        g = q['1']
        xg = g[0] - 7.62
        sh.wire(g, (xg - 7.62, g[1]), color=COL['ctl'])
        decap(sh, 'R10k', xg, g[1], side='R')
        sh.label(gate, (xg - 7.62, g[1]), 'L', 'global', 'input')
    # INA226 (0x40): IN+ = V_LDO, IN- and VBUS = V+ (Kelvin at the shunt pads), ALERT -> EN node
    m = part(sh, 'INA226', 'Sensor_Energy:INA226', xo + 12.7, Y + 53.34, refpos=(3.0, -16.5, 'left'),
             valpos=(3.0, -14.3, 'left'))
    xb = m['8'][0] - 12.7
    sh.wire(m['8'], (xb, m['8'][1]), (xb, m['9'][1]), m['9'])
    pwr(sh, 'V+', (xb, m['8'][1]))
    labat(sh, m['10'], 'L', 'V_LDO', L=2.54)
    vs = stub(sh, m['6'], (0, -1), 10.16)
    pwr(sh, '+3V3', vs)
    sh.wire(vs, (vs[0] - 7.62, vs[1]))
    decap(sh, 'C100n', vs[0] - 7.62, vs[1], side='L')
    pin_gnd(sh, m, '7')
    xa = m['1'][0] + 5.08
    ya = m['1'][1] - 5.08
    sh.wire(m['2'], (xa, m['2'][1]), (xa, ya), (xa + 5.08, ya))
    sh.wire(m['1'], (xa, m['1'][1]))
    gnd(sh, (xa + 5.08, ya))
    labat(sh, m['4'], 'R', 'I2C_SDA', L=7.62, kind='global', shape='bidirectional', color=COL['i2c'])
    labat(sh, m['5'], 'R', 'I2C_SCL', L=7.62, kind='global', shape='input', color=COL['i2c'])
    labat(sh, m['3'], 'R', 'VSUP_EN_RD', L=7.62, kind='global', shape='bidirectional', color=COL['ctl'])
    sh.rect(x0, y0, x0 + 190.5, y0 + 109.22, BOX['pwr'],
            'Fuente V+ programable (TLV75801P): 1,8 / 2,5 / 3,3 / 4,0 V, con medición INA226 (0x40)')
    sh.text('Vout = 0,55 V x (1 + 22k / Rabajo), tomada después del shunt\n'
            'S1 S0 = 00: 9k76 -> 1,80 V    01: 9k76 || 16k9 -> 2,51 V\n'
            '        10: 9k76 || 8k06 -> 3,29 V    11: las tres -> 4,01 V\n'
            'EN: 100k a GND y gates con 10k a GND: apagada al arrancar.', x0 + 110.0, y0 + 6.5, color=BOX['note'])
    sh.text('Shunt 0,2 R: IN+ e IN-/VBUS en conexión Kelvin a sus pads.\n'
            'Rango +-81,92 mV -> +-410 mA. Corte por hardware: ALERT (open-drain,\n'
            'con latch) baja el nodo EN aunque VSUP_EN esté en alto (10k en serie).\n'
            'P17 del expansor lee VSUP_EN_RD: bajo = V+ apagada.', x0 + 3.0, y0 + 94.0, color=BOX['note'])

    # ---------------- row 3: test points + power LED
    x0, y0 = 20.32, 177.8
    rails = ['+5V', '+3V3', '+3V3A', '+5VA', 'DVDD', 'V+']
    for i, n in enumerate(rails):
        x = x0 + 10.16 + i * 15.24
        pwr(sh, n, (x, y0 + 12.7))
        tp = part(sh, 'TP', 'Connector:TestPoint', x, y0 + 17.78, rot=180, prefix='TP', hide_value=True,
                  refpos=(1.5, 3.0, 'left'), valpos=(0, 0, None))
        sh.wire((x, y0 + 12.7), tp['1'])
    for i, n in enumerate(('-5VA', 'GND')):
        x = x0 + 10.16 + (6 + i) * 15.24
        tp = part(sh, 'TP', 'Connector:TestPoint', x, y0 + 15.24, prefix='TP', hide_value=True,
                  refpos=(1.5, -3.2, 'left'), valpos=(0, 0, None))
        sh.wire(tp['1'], (x, y0 + 20.32))
        if n == 'GND':
            gnd(sh, (x, y0 + 20.32))
        else:
            pwr(sh, n, (x, y0 + 20.32))
    xg = x0 + 10.16 + 7 * 15.24
    sh.wire((xg, y0 + 17.78), (xg + 7.62, y0 + 17.78))
    flag(sh, (xg + 7.62, y0 + 17.78))
    sh.rect(x0, y0, x0 + 137.16, y0 + 30.48, BOX['pwr'], 'Puntos de prueba (pads de cobre)')

    x0 = 165.1
    xl = x0 + 15.24
    pwr(sh, '+3V3', (xl, y0 + 10.16))
    r = two(sh, 'R1k', (xl, y0 + 10.16), 'D')
    d = part(sh, 'LED', 'Device:LED_Small', xl, r[2][1] + 2.54, rot=90, prefix='D',
             refpos=(2.0, -1.0, 'left'), valpos=(2.0, 1.2, 'left'))
    sh.wire(r[2], d['2'])
    gnd(sh, d['1'])
    sh.rect(x0, y0, x0 + 38.1, y0 + 30.48, BOX['pwr'], 'LED de encendido')
