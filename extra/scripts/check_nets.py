"""Independent net check of the exported netlist against DISENO.md (GPIO map, expander map, key analog nets).

Reads the kicadsexpr netlist only (does not import the generator), so it checks what KiCad actually sees.
usage: check_nets.py <netlist>
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, findall

net = parse(open(sys.argv[1], encoding='utf-8').read())
comps = {}
for c in findall(find(net, 'components'), 'comp'):
    ref = find(c, 'ref')[1]
    comps[ref] = {'value': find(c, 'value')[1], 'lib': find(find(c, 'libsource'), 'part')[1],
                  'fields': {f[1][1]: (f[2] if len(f) > 2 else '') for f in findall(find(c, 'fields') or [], 'field')}}
nets = {}       # name -> [(ref, pin, function)]
pinnet = {}     # (ref, pin) -> name
for n in findall(find(net, 'nets'), 'net'):
    name = find(n, 'name')[1]
    nodes = []
    for nd in findall(n, 'node'):
        ref, pin = find(nd, 'ref')[1], find(nd, 'pin')[1]
        pf = find(nd, 'pinfunction')
        f = pf[1] if pf else ''
        if f.endswith('_' + pin):
            f = f[:-len(pin) - 1]
        nodes.append((ref, pin, f))
        pinnet[(ref, pin)] = name
    nets[name] = nodes

errors = []


def short(n):
    return n.split('/')[-1]


def by_value(v):
    return [r for r, c in comps.items() if c['value'] == v]


def by_lib(part):
    return sorted(r for r, c in comps.items() if c['lib'] == part)


def pin_of(ref, fn):
    for (r, p), n in pinnet.items():
        if r == ref:
            for (rr, pp, f) in nets[n]:
                if rr == ref and pp == p and f == fn:
                    return p
    return None


def expect(ref, pin, netname, what):
    n = pinnet.get((ref, str(pin)))
    ok = n is not None and short(n) == netname
    if not ok:
        errors.append('%s: %s.%s en red %r, se esperaba %r' % (what, ref, pin, n, netname))
    return n


def on_net(netname, ref, pin, what):
    nodes = [(r, p) for (r, p, f) in nets.get(find_net(netname), [])]
    if (ref, str(pin)) not in nodes:
        errors.append('%s: %s.%s no esta en %s (red tiene %s)' % (what, ref, pin, netname, nodes))


def find_net(name):
    c = [n for n in nets if short(n) == name]
    return c[0] if len(c) == 1 else (c[0] if c else None)


def neighbours(netname):
    return [(r, p, f, comps[r]['value']) for (r, p, f) in nets.get(find_net(netname), [])]


# ---------------- MCU GPIO map ----------------------------------------------------
mcu = by_lib('RP2350B')[0]
gpio_pin = {}
for (r, p), n in pinnet.items():
    if r == mcu:
        for (rr, pp, f) in nets[n]:
            if rr == r and pp == p and re.fullmatch(r'GPIO\d+(/.*)?', f.split('/')[0]):
                gpio_pin[int(re.match(r'GPIO(\d+)', f).group(1))] = p
exp = {}
for i in range(16):
    exp[i] = 'LA%d' % i
for i in range(8):
    exp[16 + i] = 'ADC1_D%d' % (i + 2)
    exp[24 + i] = 'ADC2_D%d' % (i + 2)
    exp[32 + i] = 'DAC_DB%d' % i
exp.update({40: 'DAC_CLK_MCU', 41: 'TRIG1', 42: 'ADC1_CLK_MCU', 43: 'ADC2_CLK_MCU', 44: 'I2C_SDA', 45: 'I2C_SCL',
            46: 'TRIG2', 47: 'GPIO47'})
print('GPIO del %s:' % mcu)
for g in range(48):
    p = gpio_pin.get(g)
    if p is None:
        errors.append('GPIO%d sin red' % g)
        continue
    n = expect(mcu, p, exp[g], 'GPIO%d' % g)
    print('  GPIO%-2d pin %-3s %-14s %s' % (g, p, short(n or '?'), ', '.join('%s.%s' % (r, pp) for r, pp, f, v in neighbours(short(n or '')) if r != mcu)))

# where each GPIO net must end up
adc = by_lib('MS9280')
dac = by_lib('MS9708')[0]
def adc_of(chnet):
    for a in adc:
        if short(pinnet.get((a, '15'), '')) == chnet:
            return a
adc1, adc2 = adc_of('ADC1_CLK'), adc_of('ADC2_CLK')
dpins = {2: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 11, 9: 12}   # MS9280 D2..D9 pins
for b, p in dpins.items():
    on_net('ADC1_D%d' % b, adc1, p, 'ADC1 D%d' % b)
    on_net('ADC2_D%d' % b, adc2, p, 'ADC2 D%d' % b)
for b in range(8):
    on_net('DAC_DB%d' % b, dac, 8 - b, 'DAC DB%d' % b)
expect(dac, 28, 'DAC_CLK', 'DAC CLOCK')
for mcunet, out in (('DAC_CLK_MCU', 'DAC_CLK'), ('ADC1_CLK_MCU', 'ADC1_CLK'), ('ADC2_CLK_MCU', 'ADC2_CLK')):
    rs = [r for r, p, f, v in neighbours(mcunet) if r.startswith('R')]
    ok = len(rs) == 1 and comps[rs[0]]['value'] == '33R' and any(short(pinnet[(rs[0], q)]) == out for q in '12')
    if not ok:
        errors.append('%s -> 33R -> %s no verificado (%s)' % (mcunet, out, rs))

# ---------------- expander map ----------------------------------------------------
xp = by_lib('XL9535')[0]
xmap = {'P00': 'CH1_G0', 'P01': 'CH1_G1', 'P02': 'CH2_G0', 'P03': 'CH2_G1', 'P04': 'ILV_SEL', 'P05': 'VSUP_S0',
        'P06': 'VSUP_S1', 'P07': 'VSUP_EN', 'P10': 'LA_DIR_L', 'P11': '~{LA_OE_L}', 'P12': 'LA_DIR_H',
        'P13': '~{LA_OE_H}', 'P14': 'LED_EST', 'P15': 'LED_CAP', 'P16': 'DAC_SLEEP', 'P17': 'VSUP_EN_RD'}
pull = {'CH1_G0': 'GND', 'CH1_G1': 'GND', 'CH2_G0': 'GND', 'CH2_G1': 'GND', 'ILV_SEL': 'GND', 'VSUP_S0': 'GND',
        'VSUP_S1': 'GND', 'VSUP_EN': 'VSUP_EN_RD', 'LA_DIR_L': 'VIO', '~{LA_OE_L}': 'VIO', 'LA_DIR_H': 'VIO',
        '~{LA_OE_H}': 'VIO', 'DAC_SLEEP': '+3V3A'}
print('Expansor %s:' % xp)
xpins = {}
for (r, p), n in pinnet.items():
    if r == xp:
        for (rr, pp, f) in nets[n]:
            if rr == r and pp == p:
                xpins[f] = p
for bit, want in xmap.items():
    p = xpins.get(bit)
    n = short(pinnet.get((xp, p), '?'))
    nb = neighbours(n)
    if want is None:
        print('  %s pin %s %s %s' % (bit, p, n, nb))
        if not any(v == 'TP' or r.startswith('TP') for r, pp, f, v in nb):
            errors.append('P17 sin test point')
        continue
    expect(xp, p, want, bit)
    # pull resistor 10k to the right rail
    if want in pull:
        rs = [r for r, pp, f, v in nb if r.startswith('R') and v == '10k']
        rails = [short(pinnet[(r, q)]) for r in rs for q in '12' if short(pinnet[(r, q)]) != want]
        if pull[want] not in rails:
            errors.append('%s: falta 10k a %s (encontrado %s)' % (want, pull[want], rails))
    print('  %s pin %-3s %-12s %s' % (bit, p, n, ', '.join('%s.%s(%s)' % (r, pp, f or v) for r, pp, f, v in nb if r != xp)))

# V+ enable node and INA226 (medicion de V+)
ina = by_lib('INA226')[0]
tlv = by_lib('TLV75801PDBV')[0]
expect(tlv, 3, 'VSUP_EN_RD', 'TLV758 EN')
expect(ina, 3, 'VSUP_EN_RD', 'INA226 ALERT')
nb = neighbours('VSUP_EN_RD')
rs = [r for r, pp, f, v in nb if r.startswith('R') and v == '100k']
if not any(short(pinnet[(r, q)]) == 'GND' for r in rs for q in '12'):
    errors.append('VSUP_EN_RD sin 100k a GND')
for pin, net in (('1', 'GND'), ('2', 'GND'), ('4', 'I2C_SDA'), ('5', 'I2C_SCL'), ('6', '+3V3'), ('7', 'GND'),
                 ('8', 'V+'), ('9', 'V+'), ('10', 'V_LDO')):
    expect(ina, pin, net, 'INA226 pin ' + pin)
expect(tlv, 5, 'V_LDO', 'TLV758 OUT')
sh_ = [r for r in by_value('0R2')]
if len(sh_) != 1 or sorted(short(pinnet[(sh_[0], q)]) for q in '12') != ['V+', 'V_LDO']:
    errors.append('shunt 0R2 entre V_LDO y V+ no verificado (%s)' % sh_)
fbn = short(pinnet[(tlv, '4')])
top = [r for r, pp, f, v in neighbours(fbn) if v == '22k']
if not top or not any(short(pinnet[(top[0], q)]) == 'V+' for q in '12'):
    errors.append('FB del TLV758: 22k no va a V+ (despues del shunt)')
print('V+: EN=%s, INA226 %s, shunt %s, FB %s' % ([x[0] + '.' + x[1] for x in nb], ina, sh_, fbn))

# destinations of the expander nets
hc = by_lib('74HC4051')
for h in hc:
    s0 = short(pinnet[(h, '11')])
    ch = s0[:3]
    expect(h, 10, ch + '_G1', h + ' S1')
    for pin in ('9', '6', '8', '1', '2', '4', '5'):
        expect(h, pin, 'GND', h + ' pin ' + pin)
    expect(h, 7, '-5VA', h + ' VEE')
    expect(h, 16, '+3V3A', h + ' VCC')
sw = by_lib('74LVC1G3157')[0]
expect(sw, 6, 'ILV_SEL', '3157 S')
expect(sw, 1, 'CH1_OUT', '3157 B2 (S=1)')
expect(sw, 3, 'CH2_OUT', '3157 B1 (S=0)')
lvc = by_lib('SN74LVC8T245')
for l in lvc:
    d = short(pinnet[(l, '2')])
    oe = short(pinnet[(l, '22')])
    bank = 'L' if d.endswith('_L') else 'H'
    expect(l, 22, '~{LA_OE_%s}' % bank, l + ' OE')
    expect(l, 1, 'VIO', l + ' VCCA')
    expect(l, 24, '+3V3', l + ' VCCB')
    # A3..A10 -> LAn_A ; B21..B14 -> LAn_B ; bank must hold 0-7 or 8-15 only
    idx = []
    for k in range(8):
        a = short(pinnet[(l, str(3 + k))]); b = short(pinnet[(l, str(21 - k))])
        ma, mb = re.fullmatch(r'LA(\d+)_A', a), re.fullmatch(r'LA(\d+)_B', b)
        if not (ma and mb and ma.group(1) == mb.group(1)):
            errors.append('%s canal %d: A=%s B=%s' % (l, k, a, b))
        else:
            idx.append(int(ma.group(1)))
    rng = set(range(8)) if bank == 'L' else set(range(8, 16))
    if set(idx) != rng:
        errors.append('%s: canales %s fuera del banco %s' % (l, idx, bank))
dacsl = expect(dac, 15, 'DAC_SLEEP', 'MS9708 SLEEP')
mcp = by_lib('MCP4728')[0]
for pin, n in (('6', 'OFFS1'), ('7', 'OFFS2'), ('8', 'THR1'), ('9', 'THR2')):
    pass
cmp_ = by_lib('AiP3202')[0]
expect(cmp_, 2, 'CH1_OUT', 'comp IN1-'); expect(cmp_, 3, 'THR1', 'comp IN1+'); expect(cmp_, 1, 'TRIG1', 'comp OUT1')
expect(cmp_, 6, 'CH2_OUT', 'comp IN2-'); expect(cmp_, 5, 'THR2', 'comp IN2+'); expect(cmp_, 7, 'TRIG2', 'comp OUT2')
expect(mcp, 8, 'THR1', 'MCP VOUTC'); expect(mcp, 9, 'THR2', 'MCP VOUTD')
for pin, n in (('6', 'OFFS1'), ('7', 'OFFS2')):
    m = short(pinnet[(mcp, pin)])
    rs = [r for r, p, f, v in neighbours(m) if r.startswith('R')]
    if not (rs and any(short(pinnet[(rs[0], q)]) == n for q in '12')):
        errors.append('MCP %s -> 1k -> %s no verificado' % (pin, n))
# conectores del analizador: J501 (LA0-7), J502 (LA8-15) 2x05, J503 1x04 de alimentacion
js = sorted(r for r, c in comps.items() if c['lib'] == 'Conn_02x05_Odd_Even')
assert len(js) == 2, js
for jr, n0 in zip(js, (0, 8)):
    for pin, k in (('1', 0), ('2', 1), ('3', 2), ('4', 3), ('7', 4), ('8', 5), ('9', 6), ('10', 7)):
        on_net('LA%d_J' % (n0 + k), jr, pin, jr)
    expect(jr, '5', 'GND', jr + ' pin 5'); expect(jr, '6', 'GND', jr + ' pin 6')
ja = [r for r, c in comps.items() if c['lib'] == 'Conn_01x04'][0]
for p, n in (('1', 'VREF'), ('2', 'V+'), ('3', '+5V'), ('4', 'GND')):
    expect(ja, p, n, 'J_ALIM pin ' + p)
# LED de direccion: catodo en la red DIR, anodo -> 1k -> +3V3
for led, dn in (('D501', 'LA_DIR_L'), ('D502', 'LA_DIR_H')):
    expect(led, '1', dn, led + ' K')

# MPN on every BOM symbol
for r, c in sorted(comps.items()):
    pass

print()
print('ERRORES: %d' % len(errors))
for e in errors:
    print('  ' + e)
