"""Hoja MCU + USB: RP2350B, regulador interno, cristal, flash/PSRAM, USB-C, SWD, botones, expansor I2C."""
from gen_common import *

LA = ['LA%d' % i for i in range(16)]
GPIO_MAP = {}
for i in range(16):
    GPIO_MAP[i] = ('LA%d' % i, 'la', 'bidirectional')
for i in range(8):
    # orden de bits invertido (GPIO16+i = ADC1_D(9-i)) para que el bus salga sin cruces
    GPIO_MAP[16 + i] = ('ADC1_D%d' % (9 - i), 'adc1', 'input')
    GPIO_MAP[24 + i] = ('ADC2_D%d' % (9 - i), 'adc2', 'input')
    GPIO_MAP[32 + i] = ('DAC_DB%d' % i, 'dac', 'output')


def build(sh):
    X, Y = 203.2, 114.3
    u = part(sh, 'RP2350B', 'MCU_RaspberryPi:RP2350B', X, Y,
             refpos=(7.62, 56.0, 'left'), valpos=(7.62, 58.3, 'left'))
    # ---------------- right side: GPIO0..39 -> global labels
    for g in range(40):
        name, col, shape = GPIO_MAP[g]
        pin = u.by_name('GPIO%d' % g)[0]
        lab(sh, u, pin, name, L=5.08, kind='global', shape=shape, color=COL[col])
    # ---------------- left side
    def pn(name):
        return u.by_name(name)[0]
    for nm, net, col in (('USB_DM', 'USB_DM', 'usb'), ('USB_DP', 'USB_DP', 'usb'),
                         ('~{QSPI_SS}', 'QSPI_SS', 'qspi'), ('QSPI_SCLK', 'QSPI_SCLK', 'qspi'),
                         ('QSPI_SD0', 'QSPI_SD0', 'qspi'), ('QSPI_SD1', 'QSPI_SD1', 'qspi'),
                         ('QSPI_SD2', 'QSPI_SD2', 'qspi'), ('QSPI_SD3', 'QSPI_SD3', 'qspi'),
                         ('SWCLK', 'SWCLK', 'swd'), ('SWDIO', 'SWDIO', 'swd'), ('RUN', 'RUN', 'swd'),
                         ('GPIO40/ADC0', 'DAC_CLK_MCU', 'clk'), ('GPIO42/ADC2', 'ADC1_CLK_MCU', 'clk'),
                         ('GPIO43/ADC3', 'ADC2_CLK_MCU', 'clk'), ('GPIO47/ADC7', 'GPIO47', 'ref')):
        lab(sh, u, pn(nm), net, L=17.78 if 'GPIO4' in nm else 5.08, color=COL[col])
    for nm, net, col in (('GPIO41/ADC1', 'TRIG1', 'trig'), ('GPIO46/ADC6', 'TRIG2', 'trig'),
                         ('GPIO44/ADC4', 'I2C_SDA', 'i2c'), ('GPIO45/ADC5', 'I2C_SCL', 'i2c')):
        lab(sh, u, pn(nm), net, L=5.08, kind='global', shape='input' if 'TRIG' in net else 'bidirectional', color=COL[col])

    # ---------------- crystal: drawn in the clocks block, joined by local labels
    lab(sh, u, pn('XIN'), 'XIN', L=5.08, color=COL['clk'])
    nc(sh, u, pn('XOUT'))  # oscilador activo por XIN: XOUT sin conectar

    # ---------------- top power pins
    top = {n: u[pn(n)] for n in ('VREG_AVDD', 'USB_OTP_VDD', 'ADC_AVDD', 'QSPI_IOVDD', 'IOVDD', 'VREG_VIN',
                                 'VREG_LX', 'VREG_FB', 'DVDD')}
    ytop = top['IOVDD'][1]
    yr = ytop - 5.08
    for n in ('USB_OTP_VDD', 'ADC_AVDD', 'QSPI_IOVDD', 'IOVDD', 'VREG_VIN'):
        sh.wire(top[n], (top[n][0], yr))
    sh.wire((top['USB_OTP_VDD'][0], yr), (top['VREG_VIN'][0], yr))
    sh.wire((top['QSPI_IOVDD'][0], yr), (top['QSPI_IOVDD'][0], yr - 5.08))
    pwr(sh, '+3V3', (top['QSPI_IOVDD'][0], yr - 5.08))
    # VREG_AVDD: 33R from +3V3, 4.7uF to GND
    a = top['VREG_AVDD']
    na = (a[0], yr)
    sh.wire(a, na)
    ra = two(sh, 'R33s', na, 'U', side='L')
    pwr(sh, '+3V3', ra[2])
    sh.wire(na, (na[0] - 12.7, na[1]))
    decap(sh, 'C4u7s', na[0] - 7.62, na[1], side='L')
    flag(sh, (na[0] - 12.7, na[1]))
    # switching regulator: LX -> L -> DVDD ; FB and DVDD pins on DVDD rail
    lx = top['VREG_LX']
    yl = ytop - 20.32
    sh.wire(lx, (lx[0], yl))
    l1 = two(sh, 'L3u3', (lx[0], yl), 'R', side='U')
    xd = top['DVDD'][0] + 5.08
    sh.wire(l1[2], (xd, yl), (xd, yr))
    sh.wire(top['VREG_FB'], (top['VREG_FB'][0], yr))
    sh.wire(top['DVDD'], (top['DVDD'][0], yr))
    sh.wire((top['VREG_FB'][0], yr), (xd + 7.62, yr))
    decap(sh, 'C4u7s', xd + 7.62, yr)
    pwr(sh, 'DVDD', (xd, yr))
    sh.wire((xd + 7.62, yr), (xd + 17.78, yr))
    flag(sh, (xd + 17.78, yr))
    sh.text('L301 polarizado (punto = pad 1):\norientarlo como en la guía\n"Hardware design with RP2350".',
            xd + 12.7, yl - 2.54, sz=1.27, color=BOX['note'])
    # bottom: GND + VREG_PGND
    gp, pg = u[pn('GND')], u[pn('VREG_PGND')]
    yb = gp[1] + 3.81
    sh.wire(gp, (gp[0], yb))
    sh.wire(pg, (pg[0], yb), (gp[0], yb))
    gnd(sh, (gp[0], yb))
    sh.rect(X - 50.8, Y - 86.36, X + 50.8, Y + 68.58, BOX['mcu'], 'RP2350B (QFN-80)')

    # ---------------- decoupling bank (one cap per supply pin)
    bx, by = 172.72, 200.66
    caps = [('C100ns', 'IOVDD 5'), ('C100ns', 'IOVDD 15'), ('C100ns', 'IOVDD 24'), ('C100ns', 'IOVDD 29'),
            ('C100ns', 'IOVDD 41'), ('C100ns', 'IOVDD 50'), ('C100ns', 'IOVDD 60'), ('C100ns', 'IOVDD 76'),
            ('C100ns', 'QSPI_IOVDD 69'), ('C100ns', 'USB_OTP 68'), ('C100ns', 'ADC_AVDD 59'), ('C4u7s', 'VREG_VIN 64')]
    step = 10.16
    x_end = bx + step * (len(caps) - 1)
    sh.wire((bx - 5.08, by), (x_end, by))
    sh.wire((bx - 5.08, by), (bx - 5.08, by - 2.54))
    pwr(sh, '+3V3', (bx - 5.08, by - 2.54))
    sh.wire((bx, by + 5.08), (x_end, by + 5.08))
    for i, (k, txt) in enumerate(caps):
        x = bx + i * step
        two(sh, k, (x, by), 'D')
        sh.text(txt.replace(' ', '\n'), x - 1.5, by + 7.0, sz=1.0, color=BOX['note'])
    gnd(sh, (x_end, by + 5.08))
    # DVDD bank
    dx0 = x_end + 20.32
    sh.wire((dx0 - 5.08, by), (dx0 + 2 * step, by))
    sh.wire((dx0 - 5.08, by), (dx0 - 5.08, by - 2.54))
    pwr(sh, 'DVDD', (dx0 - 5.08, by - 2.54))
    sh.wire((dx0, by + 5.08), (dx0 + 2 * step, by + 5.08))
    for i, txt in enumerate(('DVDD 10', 'DVDD 32', 'DVDD 51')):
        x = dx0 + i * step
        two(sh, 'C100ns', (x, by), 'D')
        sh.text(txt.replace(' ', '\n'), x - 1.5, by + 7.0, sz=1.0, color=BOX['note'])
    gnd(sh, (dx0 + 2 * step, by + 5.08))
    sh.rect(bx - 12.7, by - 12.7, dx0 + 2 * step + 12.7, by + 15.24, BOX['mcu'],
            'Desacople RP2350B: un capacitor por pin, junto a cada pin')

    usb_block(sh, 20.32, 20.32)
    mem_block(sh, 20.32, 104.14)
    buttons_block(sh, 20.32, 165.1)
    clocks_block(sh, 20.32, 218.44)
    exp_block(sh, 271.78, 20.32)
    vref_block(sh, 271.78, 124.46)


def usb_block(sh, x0, y0):
    j = part(sh, 'USBC', 'Connector:USB_C_Receptacle_USB2.0_16P', x0 + 20.32, y0 + 38.1, prefix='J',
             refpos=(-12.7, -21.0, 'left'), valpos=(-5.0, -21.0, 'left'))
    vb = j['A4']
    e = stub(sh, vb, (1, 0), 5.08)
    sh.wire(e, (e[0], e[1] - 5.08))
    pwr(sh, 'VBUS', (e[0], e[1] - 5.08))
    flag(sh, (e[0] + 10.16, e[1] - 5.08))
    sh.wire((e[0], e[1] - 5.08), (e[0] + 10.16, e[1] - 5.08))
    # CC pull-downs
    for pin, xoff in (('A5', 5.08), ('B5', 17.78)):
        p = j[pin]
        sh.wire(p, (p[0] + xoff, p[1]))
        r = two(sh, 'R5k1', (p[0] + xoff, p[1]), 'R', side='U' if pin == 'A5' else 'D')
        sh.wire(r[2], (r[2][0] + 2.54, r[2][1]))
        gnd(sh, (r[2][0] + 2.54, r[2][1]))
    # D- (A7, B7) and D+ (A6, B6)
    xm, xp = j['A7'][0] + 2.54, j['A7'][0] + 5.08
    sh.wire(j['A7'], (xm, j['A7'][1]), (xm, j['B7'][1]), j['B7'], color=COL['usb'])
    sh.wire(j['A6'], (xp, j['A6'][1]), (xp, j['B6'][1]), j['B6'], color=COL['usb'])
    esd = part(sh, 'USBLC6', 'Power_Protection:USBLC6-2SC6', x0 + 68.58, j['A6'][1] - 0.0 + 0.0, prefix='U',
               refpos=(-3.0, 6.5, 'right'), valpos=(-3.0, 8.8, 'right'))
    # esd I/O1 left (pin1) row y, I/O2 left (pin3) row y+2.54
    sh.wire((xm, j['A7'][1]), (xm + 15.24, j['A7'][1]), color=COL['usb'])
    sh.wire((xm + 15.24, j['A7'][1]), esd['1'], color=COL['usb'])
    sh.wire((xp, j['A6'][1]), (xp + 12.7, j['A6'][1]), color=COL['usb'])
    sh.wire_v((xp + 12.7, j['A6'][1]), esd['3'], color=COL['usb'])
    pin_gnd(sh, esd, '2')
    e = stub(sh, esd['5'], (0, -1), 2.54)
    pwr(sh, 'VBUS', e)
    r1 = two(sh, 'R27', (esd['6'][0] + 5.08, esd['6'][1]), 'R', side='U')
    sh.wire(esd['6'], r1[1], color=COL['usb'])
    r2 = two(sh, 'R27', (esd['4'][0] + 5.08, esd['4'][1]), 'R', side='D')
    sh.wire(esd['4'], r2[1], color=COL['usb'])
    labat(sh, r1[2], 'R', 'USB_DM', L=5.08, color=COL['usb'])
    labat(sh, r2[2], 'R', 'USB_DP', L=5.08, color=COL['usb'])
    sh.noconn(j['A8']); sh.noconn(j['B8'])
    g = j['A1']
    e = stub(sh, g, (0, 1), 2.54)
    gnd(sh, e)
    s_ = j['SH']
    e2 = stub(sh, s_, (0, 1), 2.54)
    sh.wire(e2, e)
    sh.rect(x0, y0, x0 + 115, y0 + 78.74, BOX['usb'], 'USB-C (12 Mbit/s)')
    sh.text('CC1/CC2: 5,1k a GND (dispositivo).\nD+/D-: 27R en serie, junto al RP2350.', x0 + 2.0, y0 + 70.0, color=BOX['note'])


def mem_block(sh, x0, y0):
    f = part(sh, 'FLASH', 'instrumento:P25Q16H', x0 + 33.02, y0 + 30.48, refpos=(-12.7, -15.3, 'left'),
             valpos=(-12.7, -13.0, 'left'))
    for pin, net in (('1', 'QSPI_SS'), ('6', 'QSPI_SCLK'), ('5', 'QSPI_SD0'), ('2', 'QSPI_SD1'),
                     ('3', 'QSPI_SD2'), ('7', 'QSPI_SD3')):
        lab(sh, f, pin, net, L=7.62, color=COL['qspi'])
    vcc = f['8']
    e = stub(sh, vcc, (0, -1), 5.08)
    pwr(sh, '+3V3', e)
    sh.wire((vcc[0], vcc[1] - 2.54), (vcc[0] + 7.62, vcc[1] - 2.54))
    decap(sh, 'C100n', vcc[0] + 7.62, vcc[1] - 2.54)
    pin_gnd(sh, f, '4')
    # PSRAM (DNP)
    p = part(sh, 'PSRAM', 'Memory_RAM:APS6404L-3SQRx-SN', x0 + 93.98, y0 + 30.48, dnp=True,
             refpos=(-12.7, -15.3, 'left'), valpos=(-12.7, -13.0, 'left'))
    for pin, net in (('1', 'PSRAM_CS'), ('6', 'QSPI_SCLK'), ('5', 'QSPI_SD0'), ('2', 'QSPI_SD1'),
                     ('3', 'QSPI_SD2'), ('7', 'QSPI_SD3')):
        lab(sh, p, pin, net, L=7.62, color=COL['qspi'])
    vcc = p['8']
    e = stub(sh, vcc, (0, -1), 5.08)
    pwr(sh, '+3V3', e)
    sh.wire((vcc[0], vcc[1] - 2.54), (vcc[0] + 7.62, vcc[1] - 2.54))
    decap(sh, 'C100n', vcc[0] + 7.62, vcc[1] - 2.54, dnp=True)
    pin_gnd(sh, p, '4')
    # PSRAM CS pull-up
    cs = p['1']
    xr = cs[0] - 7.62
    rp = two(sh, 'R10k', (xr - 0.0, cs[1] - 10.16), 'D', side='L')
    pwr(sh, '+3V3', (xr, cs[1] - 10.16))
    sh.wire(rp[2], (xr, cs[1]))
    sh.rect(x0, y0, x0 + 115, y0 + 55.88, BOX['mem'], 'Memoria QSPI: flash 2 MB + PSRAM 8 MB (DNP)')
    sh.text('PSRAM opcional: CS por GPIO47 (R0 DNP en el bloque VREF).', x0 + 2.0, y0 + 52.0, color=BOX['note'])


def buttons_block(sh, x0, y0):
    # BOOTSEL: QSPI_SS -- 1k -- SW -- GND
    y = y0 + 15.24
    sh.label('QSPI_SS', (x0 + 17.78, y), 'L')
    r = two(sh, 'R1k', (x0 + 17.78, y), 'R')
    sw = part(sh, 'SW', 'Switch:SW_Push', r[2][0] + 7.62, y, prefix='SW', value='BOOTSEL',
              refpos=(0, -3.6, None), valpos=(0, 2.6, None))
    sh.wire(r[2], sw['1'])
    e = stub(sh, sw['2'], (1, 0), 2.54)
    gnd(sh, e)
    # RUN: RUN -- SW -- 1k -- GND (guia RP2350)
    y = y0 + 33.02
    sh.label('RUN', (x0 + 17.78, y), 'L')
    sw2 = part(sh, 'SW', 'Switch:SW_Push', x0 + 22.86, y, prefix='SW', value='RUN',
               refpos=(0, -3.6, None), valpos=(0, 2.6, None))
    r2 = two(sh, 'R1k', sw2['2'], 'R')
    e = stub(sh, r2[2], (1, 0), 2.54)
    gnd(sh, e)
    # SWD header
    j = part(sh, 'H3', 'Connector_Generic:Conn_01x03', x0 + 80.0, y0 + 20.32, prefix='J', value='SWD',
             refpos=(-3.0, -7.5, 'left'), valpos=(-3.0, -5.3, 'left'), mirror=True)
    lab(sh, j, '1', 'SWCLK', L=7.62, color=COL['swd'])
    e = stub(sh, j['2'], j.out('2'), 2.54)
    sh.wire(e, (e[0], e[1] + 2.54 + 2.54))
    lab(sh, j, '3', 'SWDIO', L=7.62, color=COL['swd'])
    gnd(sh, (e[0], e[1] + 5.08))
    sh.rect(x0, y0, x0 + 115, y0 + 45.72, BOX['mcu'], 'Botones y SWD')


def clocks_block(sh, x0, y0):
    rows = (('DAC_CLK_MCU', 'DAC_CLK'), ('ADC1_CLK_MCU', 'ADC1_CLK'), ('ADC2_CLK_MCU', 'ADC2_CLK'))
    for i, (a, b) in enumerate(rows):
        y = y0 + 10.16 + i * 7.62
        sh.label(a, (x0 + 20.32, y), 'L')
        r = two(sh, 'R33', (x0 + 20.32, y), 'R', side='U')
        labat(sh, r[2], 'R', b, L=7.62, kind='global', shape='output', color=COL['clk'])
    # reloj de 12 MHz: oscilador activo CMOS (YXC OT7EL89CJI) por XIN, XOUT sin conectar.
    # EN a +3V3 (activo en alto o flotante), 33R de amortiguacion en la salida, 100nF + 1uF en Vdd.
    xc = x0 + 88.9
    yc = y0 + 16.51
    y1 = part(sh, 'OSC', 'Oscillator:ASE-xxxMHz', xc, yc, prefix='Y')
    pin_gnd(sh, y1, '2', 0)
    sh.wire(y1['4'], (xc, yc - 10.16), color=COL['clk'])
    rail = (xc, yc - 10.16)
    pwr(sh, '+3V3', rail)
    sh.wire(rail, (xc - 25.4, yc - 10.16), color=COL['clk'])
    sh.wire(y1['1'], (y1['1'][0], yc - 10.16), color=COL['clk'])
    decap(sh, 'C100n', xc - 25.4, yc - 6.35, side='R')
    decap(sh, 'C1u', xc - 15.24, yc - 6.35, side='R')
    r = two(sh, 'R33', (xc + 12.7, yc), 'D', side='R')
    sh.wire(y1['3'], (xc + 12.7, yc), color=COL['clk'])
    labat(sh, r[2], 'R', 'XIN', L=5.08, color=COL['clk'])
    sh.rect(x0, y0, x0 + 115.0, y0 + 35.56, BOX['mcu'], 'Relojes: 33R en serie y oscilador activo 12 MHz (XIN)')


def exp_block(sh, x0, y0):
    u = part(sh, 'XL9535', 'instrumento:XL9535', x0 + 55.88, y0 + 43.18, refpos=(3.0, 25.5, 'left'),
             valpos=(3.0, 27.8, 'left'))
    outs = {'4': 'CH1_G0', '5': 'CH1_G1', '6': 'CH2_G0', '7': 'CH2_G1', '8': 'ILV_SEL', '9': 'VSUP_S0',
            '10': 'VSUP_S1', '11': 'VSUP_EN', '13': 'LA_DIR_L', '14': '~{LA_OE_L}', '15': 'LA_DIR_H',
            '16': '~{LA_OE_H}', '19': 'DAC_SLEEP'}
    for pin, net in outs.items():
        lab(sh, u, pin, net, L=5.08, kind='global', shape='output', color=COL['ctl'])
    lab(sh, u, '17', 'LED_EST', L=20.32, color=COL['ctl'])
    lab(sh, u, '18', 'LED_CAP', L=20.32, color=COL['ctl'])
    lab(sh, u, '20', 'VSUP_EN_RD', L=5.08, kind='global', shape='input', color=COL['ctl'])
    # left: I2C, INT, address
    lab(sh, u, '23', 'I2C_SDA', L=5.08, kind='global', color=COL['i2c'])
    lab(sh, u, '22', 'I2C_SCL', L=5.08, kind='global', color=COL['i2c'])
    sh.noconn(u['1'])
    xa = u['2'][0] - 5.08
    for pin in ('3', '2', '21'):
        sh.wire(u[pin], (xa, u[pin][1]))
    sh.wire((xa, u['3'][1]), (xa, u['21'][1] + 2.54))
    gnd(sh, (xa, u['21'][1] + 2.54))
    v = u['24']
    e = stub(sh, v, (0, -1), 5.08)
    pwr(sh, '+3V3', e)
    sh.wire((v[0], v[1] - 2.54), (v[0] + 7.62, v[1] - 2.54))
    decap(sh, 'C100n', v[0] + 7.62, v[1] - 2.54)
    pin_gnd(sh, u, '12')
    # I2C pull-ups
    xs = x0 + 5.08
    for i, net in enumerate(('I2C_SDA', 'I2C_SCL')):
        x = xs + i * 10.16
        r = two(sh, 'R2k2', (x, y0 + 15.24), 'D', side='R')
        pwr(sh, '+3V3', (x, y0 + 15.24))
        sh.wire(r[2], (x, y0 + 25.4))
        sh.label(net, (x, y0 + 25.4), 'D', 'global')
    # LEDs
    for i, (net, txt) in enumerate((('LED_EST', 'estado'), ('LED_CAP', 'captura'))):
        y = y0 + 71.12 + i * 10.16
        sh.label(net, (x0 + 10.16, y), 'L')
        r = two(sh, 'R1k', (x0 + 10.16, y), 'R', side='U')
        d = part(sh, 'LED', 'Device:LED_Small', r[2][0] + 5.08, y, rot=180, prefix='D', value=txt,
                 refpos=(0, -4.2, None), valpos=(0, -2.2, None))
        sh.wire(r[2], d['2'])
        e = stub(sh, d['1'], (1, 0), 5.08)
        gnd(sh, e)
    sh.rect(x0, y0, x0 + 116.84, y0 + 99.06, BOX['ctl'], 'Expansor I2C XL9535 (0x20) y LEDs')
    sh.text('P00-P07 y P16 tienen el estado seguro fijado del lado del destino\n(pull-down 10k / pull-up; P07: 10k en serie + 100k a GND). P10-P13: pull-up\n10k a VIO junto a los 74LVC8T245; el firmware solo los baja o los suelta.\nP17: entrada, lee el nodo EN de V+ (bajo = V+ apagada).',
            x0 + 2.0, y0 + 90.0, color=BOX['note'])


def vref_block(sh, x0, y0):
    # GPIO47 -> 0R -> divider VREF 100k/120k + 100nF ; or 0R (DNP) -> PSRAM_CS
    y = y0 + 22.86
    sh.label('GPIO47', (x0 + 7.62, y), 'L')
    xn = x0 + 12.7
    sh.wire((x0 + 7.62, y), (xn, y))
    ra = two(sh, 'R0', (xn, y), 'R', side='U')
    xd = ra[2][0] + 10.16
    sh.wire(ra[2], (xd, y))
    rt = two(sh, 'R100k', (xd, y), 'U', side='L')
    sh.wire(rt[2], (xd, rt[2][1] - 2.54))
    sh.label('VREF', (xd, rt[2][1] - 2.54), 'U', 'global')
    rb = two(sh, 'R120k', (xd, y), 'D', side='L')
    gnd(sh, rb[2])
    sh.wire((xd, y), (xd + 10.16, y))
    decap(sh, 'C100n', xd + 10.16, y)
    rdn = two(sh, 'R0', (xn, y), 'D', side='L', dnp=True)
    sh.wire(rdn[2], (xn, rdn[2][1] + 2.54))
    sh.label('PSRAM_CS', (xn, rdn[2][1] + 2.54), 'D')
    sh.rect(x0, y0, x0 + 66.04, y0 + 45.72, BOX['ctl'], 'GPIO47: VREF x 0,545 o CS PSRAM')
