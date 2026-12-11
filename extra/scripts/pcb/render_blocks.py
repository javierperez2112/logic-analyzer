"""Una imagen 2D (F.Cu + serigrafia) por bloque funcional en extra/renders/bloques/ + la placa completa. Usa render2d.py (un solo PDF)."""
import sys, os, subprocess, tempfile, json
from PIL import Image
import numpy as np
def calibrate(im):
    # la placa mide 100 x 90 mm: su contorno (Edge.Cuts) y el cobre son los unicos pixeles con color, asi que su caja da la escala
    a = np.array(im.convert('RGB')).astype(int); m = (a.max(2) - a.min(2)) > 40
    ys, xs = np.where(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    return (x1 - x0) / 100.0, x0, y0
HERE = os.path.dirname(os.path.abspath(__file__))
pcb = 'D:/Desktop/backplane-test/logic-analyzer/boards/instrumento/instrumento.kicad_pcb'
out = 'D:/Desktop/backplane-test/logic-analyzer/extra/renders/bloques'
dpi = 500.0
tmp = tempfile.mkdtemp(); pdf = os.path.join(tmp, 'p.pdf')
subprocess.run([os.environ.get('BACKPLANE_KICAD_CLI', 'kicad-cli'), 'pcb', 'export', 'pdf', '--mode-single', '--layers', 'F.Cu,F.SilkS,Edge.Cuts', '--scale', '0', '-o', pdf, pcb], check=True, capture_output=True)
subprocess.run(['pdftoppm', '-r', str(dpi), '-png', '-singlefile', pdf, os.path.join(tmp, 'p')], check=True)
im = Image.open(os.path.join(tmp, 'p.png')); S, OX, OY = calibrate(im); print('escala px/mm', S, 'alto', (90 * S))
def crop(name, x0, y0, x1, y1):
    im.crop((int(OX + x0 * S), int(OY + y0 * S), int(OX + x1 * S), int(OY + y1 * S))).save(os.path.join(out, name + '.png'))
blocks = json.load(open(os.path.join(HERE, 'blocks.json')))
cur = json.load(open(os.path.join(HERE, 'cur_fps.json')))    # ginfo.py (posiciones actuales)
os.makedirs(out, exist_ok=True)
NAMES = {'CH1': 'ch1', 'CH2': 'ch2', 'ADC1': 'adc1', 'ADC2': 'adc2', 'TRG': 'trigger', 'GEN': 'generador', 'MCU': 'mcu', 'EXP': 'expansor', 'USB': 'usb-c', 'PWR': 'alimentacion', 'LA': 'analizador'}
for b, refs in blocks.items():
    bb = [(cur[r]['x'] + cur[r]['cb'][0], cur[r]['y'] + cur[r]['cb'][1], cur[r]['x'] + cur[r]['cb'][2], cur[r]['y'] + cur[r]['cb'][3]) for r in refs if r in cur]
    x0, y0 = max(min(a for a, _, _, _ in bb) - 1.5, 0), max(min(c for _, c, _, _ in bb) - 1.5, 0)
    x1, y1 = min(max(a for _, _, a, _ in bb) + 1.5, 100), min(max(c for _, _, _, c in bb) + 1.5, 90)
    crop(NAMES[b], x0, y0, x1, y1); print(b, round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1))
crop('placa', -1, -1, 101, 91)
