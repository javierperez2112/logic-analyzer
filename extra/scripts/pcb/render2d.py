"""Imagen 2D (F.Cu + serigrafia + borde) de una zona de la placa, en mm.
render2d.py <pcb> <x> <y> <w> <h> <salida.png> [dpi=600] [capas]
La escala de la pagina A4 (kicad-cli, --scale 0) es la misma para cualquier capa: 7,016 px/mm a 100 dpi, origen (283, 90) px."""
import sys, subprocess, os, tempfile
from PIL import Image
import numpy as np
def calibrate(im):
    # la placa mide 100 x 100 mm: su contorno (Edge.Cuts) y el cobre son los unicos pixeles con color, asi que su caja da la escala
    a = np.array(im.convert('RGB')).astype(int); m = (a.max(2) - a.min(2)) > 40
    ys, xs = np.where(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    return (x1 - x0) / 100.0, x0, y0
pcb, x, y, w, h, out = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6]
dpi = float(sys.argv[7]) if len(sys.argv) > 7 else 600.0
layers = sys.argv[8] if len(sys.argv) > 8 else 'F.Cu,F.SilkS,Edge.Cuts'
tmp = tempfile.mkdtemp(); pdf = os.path.join(tmp, 'p.pdf')
subprocess.run([os.environ.get('BACKPLANE_KICAD_CLI', 'kicad-cli'), 'pcb', 'export', 'pdf', '--mode-single', '--layers', layers, '--scale', '0', '-o', pdf, pcb], check=True, capture_output=True)
subprocess.run(['pdftoppm', '-r', str(dpi), '-png', '-singlefile', pdf, os.path.join(tmp, 'p')], check=True)
im = Image.open(os.path.join(tmp, 'p.png'))
S, OX, OY = calibrate(im)
box = (int(OX + x * S), int(OY + y * S), int(OX + (x + w) * S), int(OY + (y + h) * S))
im.crop(box).save(out); print(out, box)
