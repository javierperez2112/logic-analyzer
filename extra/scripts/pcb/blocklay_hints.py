# --- planta Z (micro girado 180): ver DISENO.md. Se ejecuta dentro de blocklay.py antes de run().
import collections
def _rot(r, k): return ((cur[r]['rot'] + 90 * k + 180) % 360) - 180
LAB = ['U506', 'U507', 'RN503', 'RN506', 'RN509', 'RN512', 'C501', 'C502', 'C503', 'C504']
LAA = ['RN501', 'RN502', 'RN504', 'RN505', 'RN507', 'RN508', 'RN510', 'RN511', 'U501', 'U502', 'U503', 'U504', 'J501', 'J502']
LAX = ['J503', 'JP501', 'D501', 'D502', 'R501', 'R502', 'R503', 'R504', 'R505', 'R506', 'R507', 'U505']
GENOUT = ['J701', 'J702', 'D701', 'R709', 'R708', 'R706', 'C707', 'C708', 'U702']
MEMBERS.pop('LA')
MEMBERS['LAB'], MEMBERS['LAA'], MEMBERS['LAX'] = LAB, LAA, LAX
MEMBERS['GEN'] = [r for r in MEMBERS['GEN']]
BLOCK_OF.clear(); BLOCK_OF.update({r: b for b, rs in MEMBERS.items() for r in rs})
assert sum(len(v) for v in MEMBERS.values()) == len(cur) - 4, (sum(len(v) for v in MEMBERS.values()), len(cur))
for k in ('LA',): REGION.pop(k, None)
REGION['CH1'] = (15.5, 6.5, 81.0, 25.5); REGION['CH2'] = (15.5, 26.0, 81.0, 45.0)
REGION['ADC1'] = (85.0, 6.5, 99.5, 26.5)
REGION['ADC2'] = (69.0, 44.0, 87.0, 57.0)
REGION['TRG'] = (48.0, 46.5, 67.0, 57.5)
REGION['MCU'] = (65.5, 57.5, 90.5, 86.0)
REGION['GEN'] = (15.5, 45.0, 66.0, 70.5)
REGION['EXP'] = (36.0, 71.0, 58.0, 84.0)
REGION['PWR'] = (8.0, 74.0, 35.0, 99.5)
REGION['USB'] = (46.0, 84.0, 68.0, 99.5)
REGION['LAB'] = (84.0, 56.0, 99.5, 86.0)
REGION['LAA'] = (86.0, 78.0, 99.5, 99.5)
REGION['LAX'] = (36.0, 86.0, 60.0, 99.5)
KEEP.clear(); KEEP.update({'CH1': (0, 0), 'CH2': (0, 0)})
FIXED.clear()
for b_ in ('CH1', 'CH2'):
    for r in MEMBERS[b_]: FIXED[r] = (cur[r]['x'], cur[r]['y'], cur[r]['rot'])
for r in GENOUT: FIXED[r] = (cur[r]['x'], cur[r]['y'], cur[r]['rot'])
FIXED['U301'] = (78.0, 68.0, 180)
FIXED['U602'] = (77.4, 50.0, _rot('U602', 3))
FIXED['U601'] = (93.5, 15.0, _rot('U601', 3))
FIXED['U701'] = (61.0, 64.0, _rot('U701', 2))
FIXED['U506'] = (92.0, 79.0, _rot('U506', 2))
FIXED['U507'] = (92.0, 62.0, _rot('U507', 2))
FIXED['J301'] = (56.0, 95.0, _rot('J301', 3))
FIXBB.clear(); FIXBB.update(collections.OrderedDict([('J501', (90, 70.0)), ('J502', (90, None))]))
STRIP_GAP = 5.0
HINT.clear(); HINT.update({'U303': (78.0, 77.0), 'U304': (68.0, 62.0), 'SW301': (86.0, 80.0), 'SW302': (70.0, 80.0), 'J302': (66.0, 80.0), 'JP501': (45.0, 92.0)})
